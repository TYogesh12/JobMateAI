import logging
from typing import List, Set, Tuple
from supabase import create_client, Client
from src.config import config
from src.schemas.job import JobRecord

logger = logging.getLogger(__name__)

supabase: Client = create_client(config.SUPABASE_URL, config.SUPABASE_SERVICE_ROLE_KEY)

def fetch_existing_external_ids(external_ids: List[str]) -> Set[Tuple[str, str]]:
    """Fetches existing (source, external_job_id) tuples from Supabase."""
    existing = set()
    if not external_ids:
        return existing
        
    try:
        # We fetch source and external_job_id where external_job_id is in the list
        res = supabase.table("jobs").select("source,external_job_id").in_("external_job_id", external_ids).execute()
        for row in res.data:
            if row.get("source") and row.get("external_job_id"):
                existing.add((row["source"], row["external_job_id"]))
    except Exception as e:
        logger.error(f"Failed to fetch external IDs from Supabase: {e}")
        
    return existing

def fetch_existing_urls(urls: List[str]) -> Set[str]:
    """Fetches existing URLs from Supabase."""
    existing = set()
    if not urls:
        return existing
        
    try:
        res = supabase.table("jobs").select("url").in_("url", urls).execute()
        for row in res.data:
            if row.get("url"):
                existing.add(row["url"])
    except Exception as e:
        logger.error(f"Failed to fetch URLs from Supabase: {e}")
        
    return existing

def upsert_jobs(jobs: List[JobRecord]) -> bool:
    """Upserts jobs to Supabase."""
    if not jobs:
        return True
        
    payloads = []
    for job in jobs:
        payload = job.model_dump(exclude_none=True)
        payload.pop("status", None)  # Remove status as it's not in Supabase schema
        payload.pop("notion_synced", None)  # Transient tracking flag
        payload.pop("user_id", None)  # Keep MVP schema compatible
        payload.pop("session_id", None)
        payloads.append(payload)
        
    try:
        # Note: on_conflict requires a unique constraint on 'url' in the DB
        supabase.table("jobs").upsert(payloads, on_conflict="url").execute()
        return True
    except Exception as e:
        logger.error(f"Supabase upsert failed: {e}")
        return False
