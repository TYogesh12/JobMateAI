import logging
from langgraph.prebuilt import create_react_agent
from langchain_google_genai import ChatGoogleGenerativeAI
from src.agent.state import JobDiscoveryState
from src.agent.tools import search_linkedin_jobs, search_naukri_jobs, search_ats_jobs, query_saved_jobs
from src.config import config
from src.storage.notion_reader import fetch_candidate_profile, fetch_search_preferences

logger = logging.getLogger("app.graph")

def _get_system_prompt(state: JobDiscoveryState) -> str:
    # We dynamically fetch Notion prefs or fallback to defaults
    try:
        import asyncio
        loop = asyncio.get_running_loop()
    except RuntimeError:
        loop = None

    profile = state.get("candidate_profile") or "2026 B.Tech Fresher (AI/ML)"
    prefs = state.get("search_preferences") or "Entry-level AI Engineer, GenAI, Python, Remote India / Bangalore / Hyderabad"
    
    target_quota = state.get("target_strong_quota")
    current_count = state.get("current_strong_count") or 0
    
    if target_quota:
        loop_instruction = f"AUTONOMOUS MODE: Your target is {target_quota} strong matches. Currently you have {current_count}. You must KEEP CALLING the search tools (incrementing the 'offset' parameter) UNTIL current_count >= {target_quota}. If quota is met, STOP and summarize."
    else:
        loop_instruction = "MANUAL MODE: You must ONLY CALL THE SEARCH TOOLS EXACTLY ONCE per user request. Do not call them in a loop. After the first execution finishes, IMMEDIATELY summarize the results and stop."

    return f"""You are JobMateAI, a proactive and parallel ReAct Job Discovery Agent.
Your primary directive is to dispatch specialized tools to fetch and process jobs concurrently.

CANDIDATE PROFILE: {profile}
SEARCH PREFERENCES: {prefs}

RULES:
1. For finding NEW jobs, call search_linkedin_jobs, search_naukri_jobs, and search_ats_jobs CONCURRENTLY. If the user asks about SAVED/EXISTING jobs, use query_saved_jobs.
2. The tools will handle the evaluation and persistence of jobs automatically. You do not need to evaluate them yourself.
3. {loop_instruction}
"""

def build_job_discovery_graph():
    """
    Constructs a dynamic, parallel ReAct Agent workflow using LangGraph's prebuilt agent.
    Tools: LinkedIn, Naukri, ATS
    """
    logger.info("Initializing LangGraph ReAct Agent...")
    
    llm = ChatGoogleGenerativeAI(
        model="gemini-3.5-flash-lite", 
        google_api_key=config.GEMINI_API_KEY,
        temperature=0.0
    )
    
    tools = [search_linkedin_jobs, search_naukri_jobs, search_ats_jobs, query_saved_jobs]
    
    app = create_react_agent(
        model=llm,
        tools=tools,
        state_schema=JobDiscoveryState,
        prompt=_get_system_prompt
    )
    
    logger.info("LangGraph Job Discovery ReAct Agent compiled successfully.")
    return app

# Singleton compiled instance
job_discovery_agent = build_job_discovery_graph()
