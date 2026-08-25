import requests
from typing import List, Optional
from src.schemas.job import StandardizedDict

def fetch_greenhouse(company_slug: str) -> List[StandardizedDict]:
    url = f"https://boards-api.greenhouse.io/v1/boards/{company_slug}/jobs?content=true"
    response = requests.get(url)
    if response.status_code != 200:
        return []
    
    jobs_data = response.json().get("jobs", [])
    standardized_jobs = []
    
    for job in jobs_data:
        standardized_jobs.append(StandardizedDict(
            title=job.get("title", ""),
            company=company_slug.capitalize(),
            location=job.get("location", {}).get("name", ""),
            url=job.get("absolute_url", ""),
            job_description=job.get("content", ""), # Could be HTML
            source="greenhouse",
            external_job_id=str(job.get("id", "")),
            posted_at=job.get("updated_at"),
            raw_data=job
        ))
    return standardized_jobs

def fetch_lever(company_slug: str) -> List[StandardizedDict]:
    url = f"https://api.lever.co/v0/postings/{company_slug}?mode=json"
    response = requests.get(url)
    if response.status_code != 200:
        return []
    
    jobs_data = response.json()
    standardized_jobs = []
    
    for job in jobs_data:
        standardized_jobs.append(StandardizedDict(
            title=job.get("text", ""),
            company=company_slug.capitalize(),
            location=job.get("categories", {}).get("location", ""),
            url=job.get("hostedUrl", ""),
            job_description=job.get("descriptionPlain", "") or job.get("description", ""),
            source="lever",
            external_job_id=str(job.get("id", "")),
            posted_at=str(job.get("createdAt", "")),
            raw_data=job
        ))
    return standardized_jobs

def fetch_ashby(company_slug: str) -> List[StandardizedDict]:
    url = f"https://api.ashbyhq.com/posting-api/job-board/{company_slug}"
    response = requests.get(url)
    if response.status_code != 200:
        return []
    
    jobs_data = response.json().get("jobs", [])
    standardized_jobs = []
    
    for job in jobs_data:
        standardized_jobs.append(StandardizedDict(
            title=job.get("title", ""),
            company=company_slug.capitalize(),
            location=job.get("location", ""),
            url=job.get("jobUrl", ""),
            job_description=job.get("descriptionHtml", ""),
            source="ashby",
            external_job_id=str(job.get("id", "")),
            posted_at=job.get("publishedAt"),
            raw_data=job
        ))
    return standardized_jobs
