import asyncio
import logging
from typing import List, Optional
from notion_client import AsyncClient
from src.config import config
from src.schemas.job import JobRecord
from src.schemas.user import UserNotionConfig
from src.sync.leaky_bucket import notion_rate_limiter
from src.sync.circuit_breaker import notion_circuit_breaker, CircuitBreakerOpenException

logger = logging.getLogger("sync.notion_queue")

async def _create_notion_page(client: AsyncClient, db_id: str, job: JobRecord):
    """Low-level async page creation."""
    return await client.pages.create(
        parent={"database_id": db_id},
        properties={
            "Title": {"title": [{"text": {"content": job.title}}]},
            "Company": {"rich_text": [{"text": {"content": job.company}}]},
            "Location": {"rich_text": [{"text": {"content": job.location}}]},
            "Job URL": {"url": job.url},
            "Source": {"rich_text": [{"text": {"content": job.source}}]},
            "Match Strength": {"select": {"name": job.match_strength or "Low"}},
            "Status": {"select": {"name": "New"}}
        }
    )

async def sync_job_with_resilience(client: AsyncClient, db_id: str, job: JobRecord) -> bool:
    """
    Syncs an individual job with Leaky Bucket rate limiting and Circuit Breaker protection.
    """
    try:
        # 1. Pacing via Leaky Bucket (350ms throttle)
        await notion_rate_limiter.acquire()
        
        # 2. Resilient invocation via Circuit Breaker
        await notion_circuit_breaker.call(_create_notion_page, client, db_id, job)
        job.notion_synced = True
        logger.info(f"Successfully synced job '{job.title}' at {job.company} to Notion.")
        return True
    except CircuitBreakerOpenException:
        logger.warning(f"Notion sync skipped for {job.url} because Circuit Breaker is OPEN.")
        return False
    except Exception as e:
        logger.error(f"Failed to sync job {job.url} to Notion: {e}")
        return False

async def background_notion_sync_worker(jobs: List[JobRecord], user_config: Optional[UserNotionConfig] = None) -> int:
    """
    Asynchronous background worker:
    1. Filters only high-value matches (Strong & Medium).
    2. Uses BYON user credentials if provided, otherwise falls back to system defaults.
    3. Paces and syncs jobs without blocking the main agent loop.
    """
    api_key = user_config.notion_api_key if user_config else config.NOTION_API_KEY
    db_id = user_config.notion_jobs_db_id if user_config else config.NOTION_JOBS_DB_ID
    
    if not api_key or not db_id:
        logger.warning("Notion credentials not configured. Skipping background Notion sync.")
        return 0
        
    client = AsyncClient(auth=api_key)
    
    # Filter to only Strong and Medium matches to optimize Notion API usage
    target_jobs = [j for j in jobs if j.match_strength in ["Strong", "Medium"]]
    logger.info(f"Background Notion sync started for {len(target_jobs)} high-match jobs (out of {len(jobs)} total).")
    
    synced_count = 0
    for job in target_jobs:
        success = await sync_job_with_resilience(client, db_id, job)
        if success:
            synced_count += 1
            
    logger.info(f"Background Notion sync finished: {synced_count}/{len(target_jobs)} synced.")
    return synced_count
