import asyncio
import json
import logging
from typing import Optional, Dict, Any
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from sse_starlette.sse import EventSourceResponse
from pydantic import BaseModel
from langchain_core.messages import HumanMessage
from src.logging_config import setup_logging
from src.agent.graph import job_discovery_agent
from src.security.guardrails import SecurityGuardrails
from src.schemas.user import UserNotionConfig

# Ensure categorized logging is initialized
setup_logging()
logger = logging.getLogger("app.server")

app = FastAPI(title="JobHunt Autonomous Multi-Agent API", version="2.0.0")

# Enable CORS for local and hosted frontends (e.g. Agent Chat UI)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Adjust to specific domains in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class ChatRequest(BaseModel):
    message: str
    user_id: str = "default_user"
    session_id: Optional[str] = None
    notion_config: Optional[UserNotionConfig] = None

# Active session locks to debounce rapid-fire clicks / race conditions
active_sessions = set()

@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "jobhunt-agent-api", "version": "2.0.0"}

@app.post("/chat/stream")
async def chat_stream_endpoint(request: ChatRequest):
    """
    Server-Sent Events (SSE) streaming endpoint:
    Streams real-time agent thoughts, step progression, and final answers to the chat UI.
    """
    user_message = SecurityGuardrails.sanitize_user_message(request.message)
    session_id = request.session_id or f"session_{request.user_id}"
    
    # Thread Debouncing / Lock Check
    if session_id in active_sessions:
        raise HTTPException(
            status_code=429,
            detail="A job discovery run is already in progress for this session. Please wait for it to complete."
        )

    async def event_generator():
        active_sessions.add(session_id)
        logger.info(f"Started LangGraph run for session '{session_id}' (User: {request.user_id})")
        
        try:
            initial_state = {
                "user_id": request.user_id,
                "session_id": session_id,
                "user_notion_config": request.notion_config,
                "messages": [HumanMessage(content=user_message)],
                "raw_jobs": [],
                "validated_jobs": [],
                "novel_jobs": [],
                "evaluated_jobs": [],
                "metrics": {},
                "errors": [],
                "requires_user_clarification": False,
                "clarification_prompt": None
            }
            
            # Stream node transitions
            async for event in job_discovery_agent.astream_events(initial_state, version="v2"):
                event_kind = event.get("event")
                node_name = event.get("name")
                
                # Emit real-time status updates as nodes complete
                if event_kind == "on_chain_end" and node_name in [
                    "supervisor",
                    "parallel_ingestion",
                    "ingestion_barrier",
                    "parallel_evaluation",
                    "storage_and_sync",
                    "responder"
                ]:
                    output_data = event.get("data", {}).get("output", {})
                    yield {
                        "event": "node_complete",
                        "data": json.dumps({
                            "node": node_name,
                            "summary": f"Completed step: {node_name}",
                            "metrics": output_data.get("metrics")
                        })
                    }
                    
                # Emit final message output
                elif event_kind == "on_chat_model_end" or (event_kind == "on_chain_end" and node_name == "responder"):
                    final_messages = event.get("data", {}).get("output", {}).get("messages", [])
                    if final_messages:
                        yield {
                            "event": "message",
                            "data": json.dumps({"content": final_messages[-1].content})
                        }
                        
            yield {"event": "done", "data": json.dumps({"status": "completed"})}
            
        except Exception as e:
            logger.error(f"Error during agent execution for session {session_id}: {e}")
            yield {
                "event": "error",
                "data": json.dumps({"error": f"Agent run encountered an issue: {str(e)}"})
            }
        finally:
            active_sessions.discard(session_id)
            logger.info(f"Released session lock for '{session_id}'")

    return EventSourceResponse(event_generator())

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
