import logging
from typing import List, Set, Tuple
from src.schemas.job import JobRecord
from src.storage.supabase_client import fetch_existing_external_ids, fetch_existing_urls

logger = logging.getLogger(__name__)

def deduplicate_jobs(jobs: List[JobRecord]) -> List[JobRecord]:
    """
    Implements 3-tier multi-key deduplication:
    1. (source, external_job_id)
    2. sanitized url
    3. (company, title, location)
    
    Checks both against in-flight data and historical Supabase data.
    """
    deduped = []
    
    # In-flight tracking sets
    seen_source_ids: Set[Tuple[str, str]] = set()
    seen_urls: Set[str] = set()
    seen_composite: Set[Tuple[str, str, str]] = set()
    
    # Extract IDs for DB check
    external_ids_to_check = [j.external_job_id for j in jobs if j.external_job_id]
    urls_to_check = [j.url for j in jobs if j.url]
    
    db_source_ids: Set[Tuple[str, str]] = set()
    db_urls: Set[str] = set()
    
    if external_ids_to_check:
        db_source_ids = fetch_existing_external_ids(external_ids_to_check)
    if urls_to_check:
        db_urls = fetch_existing_urls(urls_to_check)
        
    for job in jobs:
        # Tier 1: (source, external_job_id)
        source_id = (job.source, job.external_job_id)
        if job.external_job_id and (source_id in seen_source_ids or source_id in db_source_ids):
            logger.debug(f"Duplicate found (Tier 1): {source_id}")
            continue
            
        # Tier 2: sanitized url
        if job.url and (job.url in seen_urls or job.url in db_urls):
            logger.debug(f"Duplicate found (Tier 2): {job.url}")
            continue
            
        # Tier 3: (company, title, location)
        composite_key = (job.company.lower(), job.title.lower(), job.location.lower())
        if composite_key in seen_composite:
            # We don't fetch all DB records for composite key due to scale, just in-flight
            logger.debug(f"Duplicate found (Tier 3 in-flight): {composite_key}")
            continue
            
        # If we reach here, it's novel
        seen_source_ids.add(source_id)
        seen_urls.add(job.url)
        seen_composite.add(composite_key)
        deduped.append(job)
        
    return deduped
