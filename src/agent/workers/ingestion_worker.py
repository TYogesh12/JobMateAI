import asyncio
import random
import logging
from typing import List, Dict, Any
from src.schemas.job import StandardizedDict
from src.ingestion.ats import fetch_greenhouse, fetch_lever, fetch_ashby
from src.ingestion.jobspy_scraper import run_jobspy
from src.ingestion.apify_scraper import run_apify_naukri

logger = logging.getLogger("ingestion.worker")

async def _fetch_ats_parallel(companies: List[tuple]) -> List[StandardizedDict]:
    """Fetches jobs from ATS endpoints in parallel."""
    loop = asyncio.get_running_loop()
    jobs = []
    
    for source_name, fetch_func, slug in companies:
        try:
            # ATS requests are fast and non-blocking
            ats_jobs = await loop.run_in_executor(None, fetch_func, slug)
            jobs.extend(ats_jobs)
            logger.info(f"ATS {source_name}:{slug} retrieved {len(ats_jobs)} jobs.")
        except Exception as e:
            logger.warning(f"ATS fetch failed for {source_name}:{slug}: {e}")
            
    return jobs

async def _fetch_jobspy_worker(search_term: str, location: str) -> List[StandardizedDict]:
    """
    Runs JobSpy scraper inside an isolated worker thread using asyncio.to_thread
    to ensure the main asyncio event loop and SSE streaming are never blocked.
    """
    try:
        # Add micro-jitter (0.2s - 0.8s) to prevent concurrent TLS burst patterns
        await asyncio.sleep(random.uniform(0.2, 0.8))
        logger.info(f"Launching JobSpy in worker thread for '{search_term}' in '{location}'...")
        jobs = await asyncio.to_thread(run_jobspy, search_term, location)
        logger.info(f"JobSpy finished with {len(jobs)} jobs.")
        return jobs
    except Exception as e:
        logger.error(f"JobSpy worker execution error: {e}")
        return []

async def _fetch_apify_fallback(search_term: str, location: str) -> List[StandardizedDict]:
    """Runs Apify fallback actor in worker thread."""
    try:
        logger.info(f"Launching Apify fallback in worker thread for '{search_term}'...")
        jobs = await asyncio.to_thread(run_apify_naukri, search_term, location)
        logger.info(f"Apify fallback finished with {len(jobs)} jobs.")
        return jobs
    except Exception as e:
        logger.error(f"Apify fallback error: {e}")
        return []

async def parallel_ingestion_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    LangGraph Ingestion Node:
    Fires ATS, JobSpy, and Apify Fallback concurrently.
    """
    logger.info("--- Starting Parallel Ingestion Fan-Out ---")
    search_queries = state.get("search_queries", ["AI Engineer OR ML Engineer OR Generative AI"])
    locations = state.get("target_locations", ["India"])
    
    search_term = search_queries[0] if search_queries else "AI Engineer"
    location = locations[0] if locations else "India"
    
    # Target companies for ATS (only if location matches target India/Remote)
    ats_targets = []  # Can specify local Indian ATS slugs or remote-friendly ones
    
    # Launch parallel ingestion tasks with 50 results wanted
    ats_task = _fetch_ats_parallel(ats_targets)
    jobspy_task = _fetch_jobspy_worker(search_term, location)
    
    ats_results, jobspy_results = await asyncio.gather(ats_task, jobspy_task)
    
    # Limit raw jobs to 50
    all_raw_jobs = list(ats_results) + list(jobspy_results)
    
    # Check if Naukri failed in JobSpy (0 jobs returned from Naukri) -> Trigger Apify fallback for 50 jobs
    has_naukri = any(j.source == "naukri" for j in jobspy_results)
    if not has_naukri:
        logger.warning("No Naukri jobs found in JobSpy output. Triggering Apify fallback (max 50)...")
        apify_jobs = await _fetch_apify_fallback(search_term, location)
        all_raw_jobs.extend(apify_jobs)
        
    # Cap total raw jobs to 50
    all_raw_jobs = all_raw_jobs[:50]
        
    logger.info(f"Parallel Ingestion completed: {len(all_raw_jobs)} total raw jobs retrieved.")
    return {"raw_jobs": [j.model_dump() for j in all_raw_jobs]}
