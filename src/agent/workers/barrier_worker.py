import logging
from typing import Dict, Any, List
from src.schemas.job import StandardizedDict, JobRecord
from src.processing.validator import validate_jobs
from src.processing.normalizer import normalize_job
from src.processing.deduplicator import deduplicate_jobs

logger = logging.getLogger("ingestion.barrier")

async def ingestion_barrier_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Ingestion Synchronization Barrier:
    Takes raw jobs from all parallel scrapers, performs:
    1. Schema Validation (filters malformed records)
    2. Canonical Normalization & URL Sanitization
    3. Set Deduplication (In-flight & against Supabase database)
    """
    logger.info("--- Reached Ingestion Barrier (Validation & Deduplication) ---")
    raw_dicts = state.get("raw_jobs", [])
    
    # 1. Parse raw dicts back to StandardizedDict
    raw_jobs = [StandardizedDict(**d) for d in raw_dicts]
    
    # 2. Schema Validation
    valid_jobs = validate_jobs(raw_jobs)
    dropped_validation = len(raw_jobs) - len(valid_jobs)
    logger.info(f"Validation complete: {len(valid_jobs)} valid jobs ({dropped_validation} dropped).")
    
    # 3. Canonical Normalization
    user_id = state.get("user_id", "default_user")
    session_id = state.get("session_id")
    normalized_jobs = []
    for j in valid_jobs:
        norm = normalize_job(j)
        norm.user_id = user_id
        norm.session_id = session_id
        normalized_jobs.append(norm)
        
    # 4. In-Flight & Supabase Deduplication
    novel_jobs = deduplicate_jobs(normalized_jobs)
    dropped_dupes = len(normalized_jobs) - len(novel_jobs)
    logger.info(f"Deduplication complete: {len(novel_jobs)} novel jobs ({dropped_dupes} duplicates dropped).")
    
    return {
        "validated_jobs": [j.model_dump() for j in normalized_jobs],
        "novel_jobs": [j.model_dump() for j in novel_jobs],
        "metrics": {
            "retrieved": len(raw_jobs),
            "valid": len(valid_jobs),
            "novel": len(novel_jobs),
            "duplicates": dropped_dupes
        }
    }
