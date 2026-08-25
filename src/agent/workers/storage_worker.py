import asyncio
import logging
from typing import Dict, Any, List
from src.schemas.job import JobRecord
from src.storage.supabase_client import upsert_jobs
from src.sync.notion_sync_queue import background_notion_sync_worker
from src.schemas.user import UserNotionConfig

logger = logging.getLogger("sync.storage_worker")

async def storage_and_sync_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Storage and Sync Node:
    1. Synchronously bulk-upserts all evaluated jobs to Supabase (~100ms).
    2. Detaches asynchronous background Notion sync worker with Leaky Bucket & Circuit Breaker.
    """
    logger.info("--- Reached Storage & Persistence Node ---")
    eval_dicts = state.get("evaluated_jobs", [])
    if not eval_dicts:
        logger.info("No evaluated jobs to persist.")
        return {"persisted_count": 0}

    jobs = [JobRecord(**d) for d in eval_dicts]
    
    # 1. Instantaneous Supabase Bulk Upsert
    try:
        logger.info(f"Bulk persisting {len(jobs)} jobs to Supabase...")
        loop = asyncio.get_running_loop()
        await loop.run_in_executor(None, upsert_jobs, jobs)
        logger.info("Supabase bulk persistence succeeded.")
    except Exception as e:
        logger.error(f"Supabase bulk upsert failed: {e}")
        return {"persisted_count": 0, "errors": [f"Supabase error: {e}"]}

    # 2. Trigger Detached Background Notion Sync (BYON Support)
    user_config_dict = state.get("user_notion_config")
    user_config = UserNotionConfig(**user_config_dict) if user_config_dict else None
    
    # Fire background task without blocking the agent return
    asyncio.create_task(background_notion_sync_worker(jobs, user_config))
    logger.info("Dispatched detached background Notion sync task.")
    
    return {
        "persisted_count": len(jobs),
        "notion_sync_dispatched": True
    }
