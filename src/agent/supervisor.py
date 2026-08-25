import asyncio
import logging
from typing import Dict, Any
from langchain_core.messages import HumanMessage, AIMessage
from src.storage.notion_reader import fetch_candidate_profile, fetch_search_preferences

logger = logging.getLogger("app.supervisor")

async def supervisor_router_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Supervisor Router:
    1. Loads candidate profile and preferences (from BYON or default Notion).
    2. Initializes metrics and execution parameters.
    """
    logger.info("--- Supervisor Router: Initializing Job Discovery Run ---")
    
    # Load candidate profile and preferences
    loop = asyncio.get_running_loop()
    profile = await loop.run_in_executor(None, fetch_candidate_profile)
    preferences = await loop.run_in_executor(None, fetch_search_preferences)
    
    return {
        "candidate_profile": profile or "2026 B.Tech Fresher (AI/ML)",
        "search_preferences": preferences or "Entry-level AI Engineer, GenAI, Python, Remote India / Bangalore / Hyderabad",
        "search_queries": ["AI Engineer OR ML Engineer OR Generative AI"],
        "target_locations": ["India", "Bangalore", "Hyderabad", "Remote"]
    }

async def responder_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Formulates a structured summary of the job discovery run for the user.
    """
    eval_jobs = state.get("evaluated_jobs", [])
    strong_matches = [j for j in eval_jobs if j.get("match_strength") == "Strong"]
    medium_matches = [j for j in eval_jobs if j.get("match_strength") == "Medium"]
    
    summary_lines = [
        "### Job Discovery Run Summary",
        f"- **Total Raw Jobs Processed:** {len(state.get('raw_jobs', []))}",
        f"- **Novel Jobs Evaluated:** {len(eval_jobs)}",
        f"- **Strong Matches Found:** {len(strong_matches)}",
        f"- **Medium Matches Found:** {len(medium_matches)}",
        "",
        "**Top Strong Matches:**"
    ]
    
    if strong_matches:
        for job in strong_matches[:5]:
            summary_lines.append(f"- **[{job.get('title')}]({job.get('url')})** at **{job.get('company')}** ({job.get('location')})")
            summary_lines.append(f"  *Reason:* {job.get('match_reason')}")
    else:
        summary_lines.append("- No Strong matches found in this run. Check Medium matches in your Notion / Supabase dashboard.")
        
    summary_lines.append("\n*All matching jobs have been persisted to Supabase and queued for Notion sync.*")
    
    response_text = "\n".join(summary_lines)
    logger.info("Supervisor formulated response summary.")
    
    messages = state.get("messages", [])
    messages.append(AIMessage(content=response_text))
    
    return {"messages": messages}
