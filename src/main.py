import logging
import sys
from src.storage.metrics import PipelineMetrics
from src.storage.notion_reader import fetch_candidate_profile, fetch_search_preferences
from src.ingestion.ats import fetch_greenhouse, fetch_lever, fetch_ashby
from src.ingestion.jobspy_scraper import run_jobspy
from src.processing.validator import validate_jobs
from src.processing.normalizer import normalize_job
from src.processing.deduplicator import deduplicate_jobs
from src.processing.rule_engine import evaluate_rules
from src.evaluation.llm_evaluator import evaluate_job
from src.storage.supabase_client import upsert_jobs
from src.storage.notion_writer import sync_jobs_to_notion

# Configure basic logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger(__name__)

def main():
    metrics = PipelineMetrics()
    
    # 1. Fetch live Profile and Preferences from Notion
    logger.info("Fetching Notion Candidate Profile and Search Preferences...")
    candidate_profile = fetch_candidate_profile()
    search_preferences = fetch_search_preferences()
    
    if not candidate_profile or not search_preferences:
        logger.error("Failed to load Candidate Profile or Search Preferences. Aborting run.")
        sys.exit(1)
        
    # 2. Ingestion Layer
    raw_jobs = []
    logger.info("Starting ATS Ingestion...")
    # Example companies - these could also be dynamically fetched from Notion
    ats_sources = [("greenhouse", fetch_greenhouse, "some_company_slug"), ("lever", fetch_lever, "another_slug")]
    
    for source_name, fetch_func, slug in ats_sources:
        try:
            jobs = fetch_func(slug)
            raw_jobs.extend(jobs)
            metrics.sources_searched.append(f"ATS:{source_name}")
        except Exception as e:
            logger.warning(f"ATS fetch failed for {source_name}: {e}")
            
    logger.info("Starting JobSpy Ingestion...")
    search_term = "AI Engineer OR ML Engineer OR Generative AI"
    location = "India"
    jobspy_jobs = []
    try:
        # Example search parameters based on constraints
        jobspy_jobs = run_jobspy(search_term, location)
        raw_jobs.extend(jobspy_jobs)
        metrics.sources_searched.append("JobSpy:LinkedIn/Naukri")
    except Exception as e:
        logger.warning(f"JobSpy completely failed: {e}.")
        
    # Check if Naukri failed in JobSpy (0 jobs returned from Naukri)
    has_naukri = any(j.source == "naukri" for j in jobspy_jobs)
    if not has_naukri:
        logger.warning("JobSpy returned 0 jobs for Naukri (likely 406 CAPTCHA block). Triggering Apify Fallback...")
        from src.ingestion.apify_scraper import run_apify_naukri
        apify_naukri_jobs = run_apify_naukri(search_term, location)
        if apify_naukri_jobs:
            raw_jobs.extend(apify_naukri_jobs)
            metrics.sources_searched.append("Apify:crawlerbros/naukri-scraper")
        
    metrics.jobs_retrieved = len(raw_jobs)
    if not raw_jobs:
        logger.info("No jobs retrieved. Exiting.")
        print(metrics.generate_report())
        sys.exit(0)
        
    # 3. Schema Validation
    logger.info("Validating jobs...")
    valid_jobs = validate_jobs(raw_jobs)
    metrics.rejected_by_validation = len(raw_jobs) - len(valid_jobs)
    
    # 4. Canonical Normalization & URL Sanitization
    logger.info("Normalizing jobs...")
    normalized_jobs = [normalize_job(j) for j in valid_jobs]
    
    # 5. Deduplication (In-flight & DB)
    logger.info("Deduplicating jobs...")
    novel_jobs = deduplicate_jobs(normalized_jobs)
    metrics.dropped_as_duplicates = len(normalized_jobs) - len(novel_jobs)
    
    if not novel_jobs:
        logger.info("No novel jobs after deduplication. Exiting.")
        metrics.update_notion_metrics()
        print(metrics.generate_report())
        sys.exit(0)
        
    # 6. Rule Engine & LLM Evaluation
    logger.info(f"Processing {len(novel_jobs)} novel jobs through Rule Engine & Evaluator...")
    accepted_jobs = []
    
    for job in novel_jobs:
        decision, rules_triggered, reason = evaluate_rules(job)
        
        if decision == "REJECT":
            metrics.rejected_by_rule_engine += 1
            continue
            
        # If ACCEPT or MANUAL_REVIEW, run LLM Evaluation
        scrutiny = (decision == "MANUAL_REVIEW")
        evaluated_job = evaluate_job(job, candidate_profile, search_preferences, scrutiny_flag=scrutiny)
        
        if evaluated_job.match_strength == "Strong":
            metrics.strong_matches += 1
        elif evaluated_job.match_strength == "Medium":
            metrics.medium_matches += 1
        else:
            metrics.low_matches += 1
            
        accepted_jobs.append(evaluated_job)
        
    metrics.jobs_inserted = len(accepted_jobs)
    
    # 7. Persistence and Sync
    if accepted_jobs:
        logger.info(f"Persisting {len(accepted_jobs)} jobs to Supabase...")
        upsert_jobs(accepted_jobs)
        
        logger.info("Syncing jobs to Notion...")
        synced_count = sync_jobs_to_notion(accepted_jobs)
        metrics.notion_sync_failures = len(accepted_jobs) - synced_count
        
    # 8. Report Metrics
    logger.info("Updating Summary Metrics...")
    metrics.update_notion_metrics()
    
    print(metrics.generate_report())
    logger.info("Run complete.")

if __name__ == "__main__":
    main()
