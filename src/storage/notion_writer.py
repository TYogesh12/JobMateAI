import time
import logging
from typing import List
from notion_client import Client
from src.config import config
from src.schemas.job import JobRecord

logger = logging.getLogger(__name__)
notion = Client(auth=config.NOTION_API_KEY)

def sync_jobs_to_notion(jobs: List[JobRecord]) -> int:
    """
    Syncs new jobs to the Notion Jobs Dashboard, respecting the 350ms rate limit.
    """
    if not config.NOTION_JOBS_DB_ID:
        logger.warning("NOTION_JOBS_DB_ID not set. Skipping Notion sync.")
        return 0
        
    success_count = 0
    for job in jobs:
        try:
            notion.pages.create(
                parent={"database_id": config.NOTION_JOBS_DB_ID},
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
            success_count += 1
            time.sleep(0.35)  # Enforce Notion 3 req/sec limit
        except Exception as e:
            logger.error(f"Notion sync failed for {job.url}: {e}")
            
    return success_count
