import asyncio
import json
import logging
import uuid
from typing import Optional, Dict, Any, List
from fastapi import FastAPI, HTTPException, Request, BackgroundTasks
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

app = FastAPI(title="JobMateAI Multi-Agent API", version="2.0.0")

# Enable CORS for frontend clients
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class SchedulerTriggerRequest(BaseModel):
    user_id: str

@app.post("/api/scheduler/trigger")
async def trigger_scheduler(req: SchedulerTriggerRequest, background_tasks: BackgroundTasks):
    logger.info(f"Received scheduler trigger for user: {req.user_id}")
    
    async def run_autonomous_scan():
        try:
            # Here we would fetch user BYOK key and config from Supabase.
            # For demonstration, we assume defaults are set.
            initial_state = {
                "user_id": req.user_id,
                "session_id": f"cron_{uuid.uuid4().hex[:8]}",
                "user_notion_config": None,
                "messages": [HumanMessage(content="Autonomous scheduled scan. Fetch new jobs until quota is met.")],
                "target_strong_quota": 10,
                "current_strong_count": 0,
                "pagination_offset": 0,
                "raw_jobs": [],
                "validated_jobs": [],
                "novel_jobs": [],
                "evaluated_jobs": [],
                "metrics": {},
                "errors": [],
                "requires_user_clarification": False,
                "clarification_prompt": None
            }
            logger.info("Executing autonomous ReAct loop...")
            await job_discovery_agent.ainvoke(initial_state)
            logger.info("Autonomous scan completed.")
        except Exception as e:
            logger.error(f"Autonomous scan failed: {e}")
            
    background_tasks.add_task(run_autonomous_scan)
    return {"status": "accepted", "message": "Autonomous scan triggered in background."}

class ChatRequest(BaseModel):
    message: str
    user_id: str = "default_user"
    session_id: Optional[str] = None
    notion_config: Optional[UserNotionConfig] = None

class ThreadCreate(BaseModel):
    thread_id: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None

active_sessions = set()

@app.get("/")
async def root():
    return {"status": "ok", "service": "JobMateAI API", "version": "2.0.0"}

@app.get("/info")
async def get_info():
    return {
        "version": "2.0.0",
        "status": "ok",
        "graphs": ["jobmate_agent", "agent"]
    }

@app.get("/assistants")
async def get_assistants():
    return [{
        "assistant_id": "jobmate_agent",
        "graph_id": "jobmate_agent",
        "created_at": "2026-08-25T00:00:00Z",
        "updated_at": "2026-08-25T00:00:00Z",
        "config": {},
        "metadata": {}
    }]

@app.post("/threads/search")
async def search_threads(request: Request):
    return []

@app.get("/threads")
async def get_threads():
    return []

@app.post("/threads")
async def create_thread(req: Optional[ThreadCreate] = None):
    tid = (req and req.thread_id) or str(uuid.uuid4())
    return {
        "thread_id": tid,
        "created_at": "2026-08-25T00:00:00Z",
        "updated_at": "2026-08-25T00:00:00Z",
        "metadata": (req and req.metadata) or {},
        "status": "idle",
        "values": {}
    }

@app.get("/threads/{thread_id}")
async def get_thread_by_id(thread_id: str):
    return {
        "thread_id": thread_id,
        "created_at": "2026-08-25T00:00:00Z",
        "updated_at": "2026-08-25T00:00:00Z",
        "metadata": {},
        "status": "idle",
        "values": {}
    }

@app.get("/threads/{thread_id}/state")
async def get_thread_state(thread_id: str):
    return {
        "values": {"messages": []},
        "next": [],
        "tasks": []
    }

@app.get("/threads/{thread_id}/history")
@app.post("/threads/{thread_id}/history")
async def get_thread_history(thread_id: str):
    return []

@app.post("/threads/{thread_id}/runs/stream")
async def run_thread_stream(thread_id: str, request: Request):
    body = await request.json()
    input_data = body.get("input", {})
    messages = input_data.get("messages", [])
    user_msg_text = "Scan fresh AI jobs in India"
    if messages and len(messages) > 0:
        last = messages[-1]
        user_msg_text = last.get("content", "") if isinstance(last, dict) else str(last)

    async def sse_adapter():
        active_sessions.add(thread_id)
        human_msg_id = f"human_{uuid.uuid4().hex[:8]}"
        ai_msg_id = f"ai_{uuid.uuid4().hex[:8]}"
        
        logger.info(f"Starting LangGraph run for thread '{thread_id}': '{user_msg_text}'")
        try:
            initial_state = {
                "user_id": "default_user",
                "session_id": thread_id,
                "user_notion_config": None,
                "messages": [HumanMessage(content=SecurityGuardrails.sanitize_user_message(user_msg_text))],
                "raw_jobs": [],
                "validated_jobs": [],
                "novel_jobs": [],
                "evaluated_jobs": [],
                "metrics": {},
                "errors": [],
                "requires_user_clarification": False,
                "clarification_prompt": None
            }
            
            # Send metadata header
            yield {
                "event": "metadata",
                "data": json.dumps({"run_id": thread_id})
            }
            
            # Emit user message immediately so it renders in the chat UI
            yield {
                "event": "values",
                "data": json.dumps({
                    "messages": [
                        {
                            "type": "human",
                            "content": user_msg_text,
                            "id": human_msg_id
                        }
                    ]
                })
            }
            
            # Execute the LangGraph discovery workflow
            final_output = await job_discovery_agent.ainvoke(initial_state)
            
            # Emit status updates
            yield {
                "event": "updates",
                "data": json.dumps({
                    "responder": {
                        "metrics": final_output.get("metrics", {})
                    }
                })
            }
            
            # Emit full conversation with final AI message
            ai_msgs = final_output.get("messages", [])
            ai_text = ai_msgs[-1].content if ai_msgs else "Discovery completed."
            
            yield {
                "event": "values",
                "data": json.dumps({
                    "messages": [
                        {
                            "type": "human",
                            "content": user_msg_text,
                            "id": human_msg_id
                        },
                        {
                            "type": "ai",
                            "content": ai_text,
                            "id": ai_msg_id
                        }
                    ]
                })
            }
            
            # Send valid JSON end event to satisfy client parser
            yield {
                "event": "end",
                "data": json.dumps({"status": "completed"})
            }
            
        except asyncio.CancelledError:
            logger.warning(f"Thread {thread_id} was cancelled by client disconnection.")
            raise
        except Exception as e:
            logger.error(f"Error during execution of thread {thread_id}: {e}", exc_info=True)
            yield {
                "event": "values",
                "data": json.dumps({
                    "messages": [
                        {
                            "type": "human",
                            "content": user_msg_text,
                            "id": human_msg_id
                        },
                        {
                            "type": "ai",
                            "content": f"### Execution Error\nAn error occurred: {str(e)}",
                            "id": ai_msg_id
                        }
                    ]
                })
            }
            yield {
                "event": "end",
                "data": json.dumps({"status": "error"})
            }
        finally:
            active_sessions.discard(thread_id)
            logger.info(f"Released session lock for thread '{thread_id}'")

    return EventSourceResponse(sse_adapter(), ping=15)

@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "jobmate-agent-api", "version": "2.0.0"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
