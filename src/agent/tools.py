import asyncio
import logging
import time
from typing import List, Dict, Any, Annotated
from langchain_core.tools import tool
from langgraph.prebuilt import InjectedState
from google import genai
from google.genai import types
from pydantic import BaseModel, Field

from src.config import config
from src.schemas.job import JobRecord, StandardizedDict
from src.schemas.user import UserNotionConfig
from src.processing.rule_engine import evaluate_rules
from src.security.guardrails import SecurityGuardrails

from src.ingestion.jobspy_scraper import run_jobspy
from src.ingestion.apify_scraper import run_apify_naukri
from src.ingestion.ats import fetch_greenhouse, fetch_lever, fetch_ashby
from src.storage.supabase_client import upsert_jobs
from src.sync.notion_sync_queue import background_notion_sync_worker

logger = logging.getLogger("agent.tools")
logging.getLogger("google_genai.models").setLevel(logging.ERROR)

client = genai.Client(api_key=config.GEMINI_API_KEY)

class RateLimiter:
    def __init__(self, rpm: int):
        self.delay = 60.0 / rpm
        self.last_call = 0.0
        self.lock = asyncio.Lock()

    async def wait(self):
        async with self.lock:
            now = time.monotonic()
            elapsed = now - self.last_call
            if elapsed < self.delay:
                await asyncio.sleep(self.delay - elapsed)
            self.last_call = time.monotonic()

# Limit to 14 requests per minute to stay under the 15 RPM Free Tier quota
gemini_rate_limiter = RateLimiter(14)

class JobEvaluation(BaseModel):
    index: int = Field(description="The index of the job in the provided list")
    match_strength: str = Field(description="Must be Strong, Medium, or Low")
    match_reason: str = Field(description="2-4 concise bullets citing candidate profile evidence")

class BatchLLMEvalResult(BaseModel):
    evaluations: list[JobEvaluation]

async def _evaluate_job_batch(
    jobs: List[JobRecord],
    candidate_profile: str,
    search_preferences: str
) -> List[JobRecord]:
    # Phase 1: Rule Engine Fast-Path
    llm_jobs_to_eval = []
    
    for i, job in enumerate(jobs):
        decision, rules_triggered, reason = evaluate_rules(job)
        if decision == "REJECT":
            job.match_strength = "Low"
            job.match_reason = f"Rejected by Rule Engine: {reason}"
        else:
            llm_jobs_to_eval.append((i, job, decision))

    if not llm_jobs_to_eval:
        return jobs

    # Phase 2: Batch LLM Evaluation
    prompt_lines = [
        "You are a strict job eligibility evaluation engine.",
        f"CANDIDATE PROFILE: {candidate_profile}",
        f"SEARCH PREFERENCES: {search_preferences}",
        "\nJOBS TO EVALUATE:"
    ]

    for index, job, decision in llm_jobs_to_eval:
        scrutiny = "(NOTE: Flagged for MANUAL_REVIEW by rules. Scrutinize strictly.)" if decision == "MANUAL_REVIEW" else ""
        safe_desc = SecurityGuardrails.wrap_untrusted_job_description(job.job_description[:2000]) # truncated slightly more for batching
        prompt_lines.append(f"\n--- JOB {index} ---")
        prompt_lines.append(f"Title: {job.title} | Company: {job.company} | Location: {job.location} {scrutiny}")
        prompt_lines.append(f"Description:\n{safe_desc}")

    prompt_lines.append("\nEvaluate technical alignment and eligibility for all jobs above. Allowed match_strength: Strong, Medium, Low.")
    prompt = "\n".join(prompt_lines)

    max_retries = 3
    for attempt in range(max_retries):
        try:
            await gemini_rate_limiter.wait()
            loop = asyncio.get_running_loop()
            response = await loop.run_in_executor(
                None,
                lambda: client.models.generate_content(
                    model='gemini-3.5-flash-lite',
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        response_mime_type="application/json",
                        response_schema=BatchLLMEvalResult,
                        temperature=0.0
                    )
                )
            )
            result = BatchLLMEvalResult.model_validate_json(response.text)
            
            # Map results back to jobs using index
            for eval_res in result.evaluations:
                if 0 <= eval_res.index < len(jobs):
                    jobs[eval_res.index].match_strength = eval_res.match_strength
                    jobs[eval_res.index].match_reason = eval_res.match_reason
            
            break
        except Exception as e:
            if "429" in str(e) and attempt < max_retries - 1:
                logger.warning(f"Batch evaluation rate limited. Retrying... (Attempt {attempt+1}/{max_retries})")
                await asyncio.sleep(15)
            else:
                logger.error(f"Batch evaluation failed: {e}")
                for index, job, _ in llm_jobs_to_eval:
                    if not job.match_strength:
                        job.match_strength = "Low"
                        job.match_reason = f"Evaluation failed: {str(e)}"
                break

    return jobs

async def _process_scraped_jobs(
    raw_jobs: List[StandardizedDict],
    state: dict,
    source_name: str
) -> str:
    if not raw_jobs:
        return f"No jobs found on {source_name}."

    logger.info(f"[{source_name}] Evaluating {len(raw_jobs)} jobs in batches...")
    candidate_profile = state.get("candidate_profile", "")
    search_preferences = state.get("search_preferences", "")
    user_config_dict = state.get("user_notion_config")
    user_config = UserNotionConfig(**user_config_dict) if user_config_dict else None

    jobs = [JobRecord(**d.model_dump()) for d in raw_jobs]
    
    # Process in batches of 15 to fit context window and optimize RPM
    batch_size = 15
    evaluated_jobs = []
    
    for i in range(0, len(jobs), batch_size):
        batch = jobs[i:i + batch_size]
        logger.info(f"[{source_name}] Processing batch {i//batch_size + 1}/{(len(jobs) + batch_size - 1)//batch_size}")
        eval_batch = await _evaluate_job_batch(batch, candidate_profile, search_preferences)
        evaluated_jobs.extend(eval_batch)

    try:
        loop = asyncio.get_running_loop()
        await loop.run_in_executor(None, upsert_jobs, evaluated_jobs)
        asyncio.create_task(background_notion_sync_worker(evaluated_jobs, user_config))
    except Exception as e:
        logger.error(f"[{source_name}] Persistence error: {e}")

    strong = sum(1 for j in evaluated_jobs if j.match_strength == "Strong")
    medium = sum(1 for j in evaluated_jobs if j.match_strength == "Medium")
    
    return f"Processed {len(evaluated_jobs)} jobs from {source_name}. Found {strong} Strong, {medium} Medium matches."

@tool
async def search_linkedin_jobs(
    query: str, 
    location: str, 
    state: Annotated[dict, InjectedState]
) -> str:
    """Searches for jobs on LinkedIn using the provided query and location, and evaluates them."""
    logger.info(f"Triggering LinkedIn pipeline for '{query}' in '{location}'")
    try:
        jobs = await asyncio.to_thread(run_jobspy, query, location, site_name=["linkedin"])
        return await _process_scraped_jobs(jobs, state, "LinkedIn")
    except Exception as e:
        return f"Error scraping LinkedIn: {e}"

@tool
async def search_naukri_jobs(
    query: str, 
    location: str, 
    state: Annotated[dict, InjectedState]
) -> str:
    """Searches for jobs on Naukri. Automatically falls back to Apify if CAPTCHA blocks JobSpy."""
    logger.info(f"Triggering Naukri pipeline for '{query}' in '{location}'")
    jobs = []
    try:
        jobs = await asyncio.to_thread(run_jobspy, query, location, site_name=["naukri"])
    except Exception as e:
        logger.warning(f"Naukri JobSpy failed, preparing fallback: {e}")
        
    if not jobs:
        logger.info("Falling back to Apify Naukri...")
        try:
            jobs = await asyncio.to_thread(run_apify_naukri, query, location)
        except Exception as e:
            logger.warning(f"Apify Naukri fallback failed: {e}")
            return "Naukri CAPTCHA triggered and Apify quota is exhausted. Skipping Naukri for this run."

    return await _process_scraped_jobs(jobs, state, "Naukri")

@tool
async def search_ats_jobs(
    companies: List[str], 
    state: Annotated[dict, InjectedState]
) -> str:
    """Searches supported ATS boards (Greenhouse, Lever) for the specified company slugs."""
    logger.info(f"Triggering ATS pipeline for companies: {companies}")
    jobs = []
    loop = asyncio.get_running_loop()
    for slug in companies:
        try:
            ats_jobs = await loop.run_in_executor(None, fetch_greenhouse, slug)
            jobs.extend(ats_jobs)
        except Exception as e:
            logger.warning(f"Failed ATS fetch for {slug}: {e}")
            
    return await _process_scraped_jobs(jobs, state, "ATS")


@tool
def query_saved_jobs(query_text: str = "", match_strength: str = None, limit: int = 20) -> str:
    """
    Queries the JobMateAI database for jobs that were previously scraped and saved.
    Use this when the user asks questions about existing jobs (e.g. "show me strong matches", "what jobs did you find yesterday?").
    
    Args:
        query_text: A general search term to filter by job title.
        match_strength: Optional filter (e.g. "Strong", "Medium", "Low").
        limit: Max number of results to return (default 20).
    """
    try:
        from src.storage.supabase_client import supabase
        
        q = supabase.table("jobs").select("title,companyName,location,salary,match_strength,match_reason,url")
        if match_strength:
            q = q.eq("match_strength", match_strength)
        if query_text:
            q = q.ilike("title", f"%{query_text}%")
            
        res = q.order("created_at", desc=True).limit(limit).execute()
        
        jobs = res.data
        if not jobs:
            return "No saved jobs found matching the criteria."
            
        summary = f"Found {len(jobs)} saved jobs:\n"
        for j in jobs:
            summary += f"- {j.get('title')} at {j.get('companyName')} ({j.get('match_strength')} match)\n"
            summary += f"  Location: {j.get('location')}, Salary: {j.get('salary')}\n"
            summary += f"  Reason: {j.get('match_reason')}\n"
            summary += f"  URL: {j.get('url')}\n\n"
            
        return summary
    except Exception as e:
        return f"Error querying database: {e}"
