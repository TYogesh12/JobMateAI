import asyncio
import logging
from typing import Dict, Any, List
from google import genai
from google.genai import types
from src.config import config
from src.schemas.job import JobRecord, LLMEvalResult
from src.processing.rule_engine import evaluate_rules
from src.security.guardrails import SecurityGuardrails

logger = logging.getLogger("evaluation.worker")

# Suppress verbose Automatic Function Calling (AFC) logs from google_genai SDK
logging.getLogger("google_genai.models").setLevel(logging.ERROR)

# Semaphore to strictly control concurrent LLM requests and eliminate 429 errors
llm_semaphore = asyncio.Semaphore(3)

# Global GenAI Client
client = genai.Client(api_key=config.GEMINI_API_KEY)

async def _evaluate_single_job_async(
    job: JobRecord,
    candidate_profile: str,
    search_preferences: str,
    scrutiny_flag: bool = False
) -> JobRecord:
    """
    Evaluates an individual job asynchronously using Gemini with semaphore rate-limiting
    and security prompt injection wrappers.
    """
    # 1. Deterministic Rule Engine Gatekeeper (0 Token Cost)
    decision, rules_triggered, reason = evaluate_rules(job)
    
    if decision == "REJECT":
        logger.info(f"Rule Engine REJECTED '{job.title}' at {job.company} (Reason: {reason})")
        job.match_strength = "Low"
        job.match_reason = f"Rejected by Rule Engine: {reason}"
        return job

    # If MANUAL_REVIEW or ACCEPT, proceed to LLM with scrutiny context
    scrutiny_text = ""
    if decision == "MANUAL_REVIEW" or scrutiny_flag:
        scrutiny_text = "NOTE: This job was flagged for MANUAL_REVIEW by the rule engine (e.g., ambiguous experience or contract role). Scrutinize strictly."

    # 2. Security Guardrail: Wrap untrusted job description in XML boundaries
    safe_description = SecurityGuardrails.wrap_untrusted_job_description(job.job_description[:4000])

    prompt = f"""
    You are a strict job eligibility evaluation engine for a 2026 B.Tech Fresher (AI/ML/Agentic Workflows).
    
    CANDIDATE PROFILE:
    {candidate_profile}
    
    SEARCH PREFERENCES:
    {search_preferences}
    
    JOB POSTING TO EVALUATE:
    Title: {job.title}
    Company: {job.company}
    Location: {job.location}
    Description:
    {safe_description}
    
    {scrutiny_text}
    
    Evaluate technical alignment and fresher eligibility. Do NOT invent candidate skills or compromise on experience requirements.
    Allowed match_strength: Strong, Medium, Low.
    Produce concise match_reason bullets citing evidence from the profile and the job description.
    """

    # 3. LLM Invocation with Semaphore Concurrency Control
    async with llm_semaphore:
        max_retries = 3
        for attempt in range(max_retries):
            try:
                # Small micro-delay to prevent bursting
                await asyncio.sleep(0.5)
                
                # Execute async generation
                loop = asyncio.get_running_loop()
                response = await loop.run_in_executor(
                    None,
                    lambda: client.models.generate_content(
                        model='gemini-3.6-flash',
                        contents=prompt,
                        config=types.GenerateContentConfig(
                            response_mime_type="application/json",
                            response_schema=LLMEvalResult,
                            temperature=0.0
                        )
                    )
                )
                
                result = LLMEvalResult.model_validate_json(response.text)
                job.match_strength = result.match_strength
                job.match_reason = result.match_reason
                logger.info(f"LLM Evaluated '{job.title}' -> Match: {job.match_strength}")
                break
            except Exception as e:
                if "429" in str(e) and attempt < max_retries - 1:
                    logger.warning(f"Rate limited (429) on '{job.title}'. Backing off 10s... (Attempt {attempt+1}/{max_retries})")
                    await asyncio.sleep(10)
                else:
                    logger.error(f"LLM evaluation failed for '{job.url}': {e}")
                    job.match_strength = "Low"
                    job.match_reason = f"Evaluation failed: {str(e)}"
                    break

    return job

async def parallel_evaluation_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    LangGraph Parallel Evaluation Pool:
    Dispatches novel jobs across parallel workers using asyncio.gather.
    """
    logger.info("--- Starting Parallel Evaluation Pool ---")
    novel_dicts = state.get("novel_jobs", [])
    if not novel_dicts:
        logger.info("No novel jobs to evaluate.")
        return {"evaluated_jobs": []}

    candidate_profile = state.get("candidate_profile", "")
    search_preferences = state.get("search_preferences", "")
    
    novel_jobs = [JobRecord(**d) for d in novel_dicts]
    
    # Launch evaluation for all jobs concurrently (controlled by llm_semaphore)
    tasks = [
        _evaluate_single_job_async(job, candidate_profile, search_preferences)
        for job in novel_jobs
    ]
    
    evaluated_jobs = await asyncio.gather(*tasks)
    
    # Count matches
    strong = sum(1 for j in evaluated_jobs if j.match_strength == "Strong")
    medium = sum(1 for j in evaluated_jobs if j.match_strength == "Medium")
    low = sum(1 for j in evaluated_jobs if j.match_strength == "Low")
    
    logger.info(f"Parallel Evaluation finished: {strong} Strong, {medium} Medium, {low} Low matches.")
    
    return {
        "evaluated_jobs": [j.model_dump() for j in evaluated_jobs],
        "metrics": {
            "evaluated_total": len(evaluated_jobs),
            "strong": strong,
            "medium": medium,
            "low": low
        }
    }
