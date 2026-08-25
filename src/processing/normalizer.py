import logging
from typing import List, Optional
from urllib.parse import urlparse, urlunparse, parse_qs, urlencode
from src.schemas.job import StandardizedDict, JobRecord

logger = logging.getLogger(__name__)

def sanitize_url(url: str) -> str:
    """
    Strips UTM and tracking tokens from URLs.
    """
    if not url:
        return url
        
    try:
        parsed = urlparse(url)
        query_params = parse_qs(parsed.query)
        
        # Keys to remove
        keys_to_remove = [k for k in query_params.keys() if k.startswith("utm_") or k in ["trk", "ref", "session_id"]]
        for k in keys_to_remove:
            del query_params[k]
            
        new_query = urlencode(query_params, doseq=True)
        sanitized = urlunparse((parsed.scheme, parsed.netloc, parsed.path, parsed.params, new_query, parsed.fragment))
        return sanitized
    except Exception as e:
        logger.warning(f"Failed to sanitize URL {url}: {e}")
        return url

def normalize_job(job: StandardizedDict) -> JobRecord:
    """
    Converts a StandardizedDict to a Canonical JobRecord, applying URL sanitization.
    """
    sanitized_url = sanitize_url(job.url)
    
    return JobRecord(
        title=job.title.strip(),
        company=job.company.strip(),
        location=job.location.strip(),
        url=sanitized_url,
        job_description=job.job_description.strip(),
        source=job.source.strip().lower(),
        external_job_id=job.external_job_id,
        posted_at=job.posted_at,
        raw_data=job.raw_data
    )
