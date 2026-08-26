from google import genai
from google.genai import types
from src.config import config
from src.schemas.job import JobRecord, LLMEvalResult
import logging

logger = logging.getLogger(__name__)

# Suppress verbose Automatic Function Calling (AFC) logs from google_genai SDK
logging.getLogger("google_genai.models").setLevel(logging.ERROR)

client = genai.Client(api_key=config.GEMINI_API_KEY)

def evaluate_job(job: JobRecord, candidate_profile: str, search_preferences: str, scrutiny_flag: bool = False) -> JobRecord:
    """
    Evaluates a job against the candidate profile and preferences using LLM.
    Updates job.match_strength and job.match_reason.
    """
    scrutiny_text = ""
    if scrutiny_flag:
        scrutiny_text = "NOTE: This job was flagged for MANUAL_REVIEW by the rule engine (e.g., ambiguous experience, contract role). Please scrutinize heavily."
        
    prompt = f"""
    You are an evaluation engine for a 2026 B.Tech Fresher (AI/ML/Agentic Workflows).
    
    CANDIDATE PROFILE:
    {candidate_profile}
    
    SEARCH PREFERENCES:
    {search_preferences}
    
    JOB POSTING TO EVALUATE:
    Title: {job.title}
    Company: {job.company}
    Location: {job.location}
    Description: {job.job_description[:4000]}  # Truncated to avoid context limits if extremely long
    
    {scrutiny_text}
    
    Evaluate technical alignment and fresher eligibility. Do NOT invent candidate skills.
    Allowed match_strength: Strong, Medium, Low.
    Produce concise match_reason bullets citing evidence from the profile and the job description.
    """
    
    import time
    max_retries = 3
    for attempt in range(max_retries):
        try:
            # Sleep 4 seconds to respect the 15 RPM Free Tier limit
            time.sleep(4)
            
            response = client.models.generate_content(
                model='gemini-3.5-flash-lite',
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=LLMEvalResult,
                    temperature=0.0
                )
            )
            result = LLMEvalResult.model_validate_json(response.text)
            job.match_strength = result.match_strength
            job.match_reason = result.match_reason
            break
        except Exception as e:
            if "429" in str(e) and attempt < max_retries - 1:
                logger.warning(f"Rate limited (429) for {job.url}. Retrying in 60s... (Attempt {attempt+1}/{max_retries})")
                time.sleep(60)
            else:
                logger.error(f"LLM Evaluation failed for {job.url}: {e}")
                job.match_strength = "Low"
                job.match_reason = f"Evaluation failed: {str(e)}"
                break
        
    return job
