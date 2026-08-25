import logging
from typing import List
from src.schemas.job import StandardizedDict

logger = logging.getLogger(__name__)

def validate_jobs(jobs: List[StandardizedDict]) -> List[StandardizedDict]:
    """
    Validates that required fields are present.
    """
    valid_jobs = []
    for job in jobs:
        missing = []
        if not job.title: missing.append("title")
        if not job.company: missing.append("company")
        if not job.url: missing.append("url")
        if not job.source: missing.append("source")
        
        if missing:
            logger.warning(f"Job rejected by validation due to missing fields: {missing}. URL: {job.url}")
            continue
        valid_jobs.append(job)
    return valid_jobs
