from jobspy import scrape_jobs
from typing import List, Optional
import pandas as pd
from src.schemas.job import StandardizedDict
from src.config import config
import logging

logger = logging.getLogger(__name__)

def run_jobspy(search_term: str, location: str, site_name: List[str] = ["linkedin", "naukri"], results_wanted: int = 50) -> List[StandardizedDict]:
    """
    Runs python-jobspy with proxy support if configured.
    """
    proxies = None
    if config.ROTATING_PROXY_URL:
        proxies = {
            "http": config.ROTATING_PROXY_URL,
            "https": config.ROTATING_PROXY_URL,
        }
        
    try:
        jobs_df: pd.DataFrame = scrape_jobs(
            site_name=site_name,
            search_term=search_term,
            location=location,
            results_wanted=results_wanted,
            country_emails_top_el="in",
            proxies=proxies,
            job_type="fulltime",
            hours_old=72  # Filter for jobs posted in the last 3 days
        )
        
        if jobs_df is None or jobs_df.empty:
            return []
            
        standardized_jobs = []
        for index, row in jobs_df.iterrows():
            job_dict = row.to_dict()
            
            # Handle potential nan values from pandas and non-serializable dates
            for k, v in job_dict.items():
                if pd.isna(v):
                    job_dict[k] = ""
                elif hasattr(v, 'isoformat'):
                    job_dict[k] = v.isoformat()
                elif hasattr(v, '__str__') and not isinstance(v, (str, int, float, bool, dict, list)):
                    job_dict[k] = str(v)
                    
            standardized_jobs.append(StandardizedDict(
                title=str(job_dict.get("title", "")),
                company=str(job_dict.get("company", "")),
                location=str(job_dict.get("location", "")),
                url=str(job_dict.get("job_url", "")),
                job_description=str(job_dict.get("description", "")),
                source=str(job_dict.get("site", "jobspy")),
                external_job_id=str(job_dict.get("id")) if job_dict.get("id") else None,
                posted_at=str(job_dict.get("date_posted")) if job_dict.get("date_posted") else None,
                raw_data=job_dict
            ))
            
        return standardized_jobs
    except Exception as e:
        logger.error(f"Jobspy failed: {str(e)}")
        raise e
