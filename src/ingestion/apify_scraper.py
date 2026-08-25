from apify_client import ApifyClient
from typing import List, Optional
import os
import logging
from src.schemas.job import StandardizedDict

logger = logging.getLogger(__name__)

def run_apify_naukri(keyword: str, location: str, max_items: int = 50) -> List[StandardizedDict]:
    """
    Runs the crawlerbros/naukri-scraper Apify actor as a fallback for Naukri ingestion.
    """
    token = os.environ.get("APIFY_API_TOKEN")
    if not token:
        logger.error("APIFY_API_TOKEN is not set in environment. Cannot run Apify fallback.")
        return []
        
    client = ApifyClient(token)
    
    # Input schema for crawlerbros/naukri-scraper
    run_input = {
        "keyword": keyword,
        "location": location,
        "maxItems": max_items,
        "sortBy": "date"
    }
    
    logger.info(f"Starting Apify fallback for Naukri with keyword: '{keyword}' in '{location}'")
    
    try:
        # Run the actor and wait for it to finish
        run = client.actor("crawlerbros/naukri-scraper").call(run_input=run_input)
        
        dataset_id = run.get("defaultDatasetId") if isinstance(run, dict) else getattr(run, "default_dataset_id", getattr(run, "defaultDatasetId", None))
        dataset_items = client.dataset(dataset_id).list_items().items
        
        if not dataset_items:
            logger.info("Apify fallback returned no results for Naukri.")
            return []
            
        standardized_jobs = []
        for item in dataset_items:
            # Map Apify Naukri fields to StandardizedDict
            title = str(item.get("title", item.get("designation", "")))
            company = str(item.get("companyName", item.get("company", item.get("employer", ""))))
            job_location = str(item.get("location", ""))
            url = str(item.get("jobUrl", item.get("url", "")))
            description = str(item.get("jobDescription", item.get("description", item.get("jd", ""))))
            external_job_id = str(item.get("jobId", item.get("id", "")))
            posted_at = str(item.get("postedDate", item.get("date_posted", "")))
            
            # Skip invalid records as per Validation rules
            if not title or not company or not url or not description:
                continue
                
            standardized_jobs.append(StandardizedDict(
                title=title,
                company=company,
                location=job_location,
                url=url,
                job_description=description,
                source="naukri",
                external_job_id=external_job_id if external_job_id else None,
                posted_at=posted_at if posted_at else None,
                raw_data=item
            ))
            
        logger.info(f"Apify fallback successfully scraped {len(standardized_jobs)} valid jobs from Naukri.")
        return standardized_jobs
        
    except Exception as e:
        logger.error(f"Apify Naukri scraper failed: {e}")
        return []
