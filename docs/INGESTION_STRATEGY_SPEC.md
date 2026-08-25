# Ingestion Strategy Specification

Version: 1.0

## Purpose

Defines the ingestion layer for the Personal AI Job Discovery Pipeline. This layer abstracts data collection from the processing pipeline by fetching jobs from diverse sources, handling proxies/rate limits, and transforming payloads into a Standardized Dict before downstream validation and deduplication.

## Ingestion Sources

The pipeline relies on a three-tier ingestion strategy to optimize for cost, structure, and reliability.

### Tier 1: Direct ATS Endpoints (Primary)
Directly poll public JSON endpoints from major Applicant Tracking Systems (ATS) for a curated list of target tech/AI companies.
- **Advantages:** Zero cost, pristine structured data, real-time freshness, zero anti-bot risk.
- **Supported ATS:**
  - Greenhouse: `GET https://boards-api.greenhouse.io/v1/boards/{company}/jobs?content=true`
  - Lever: `GET https://api.lever.co/v0/postings/{company}?mode=json`
  - Ashby: `GET https://api.ashbyhq.com/posting-api/job-board/{company}`

### Tier 2: Open-Source Aggregation (Secondary)
Use `python-jobspy` within the scheduled Python worker to scrape broad job boards without third-party platform dependencies.
- **Advantages:** Free local execution, broad coverage.
- **Supported Platforms:** LinkedIn, Naukri, Indeed, Glassdoor.
- **Constraint:** Requires a proxy rotation mechanism to avoid IP bans when run frequently from cloud environments.

### Tier 3: Apify Actors (Fallback)
Maintain configured Apify actors as a fallback mechanism if `python-jobspy` fails completely (e.g., due to aggressive DOM updates on LinkedIn).
- **See `APIFY_ACTORS_SPEC.md` for configuration and trigger conditions.**

## Standardized Dict Schema

Regardless of the ingestion source, every scraped job must be transformed into the following standard dictionary before it is passed to the pipeline's Schema Validation step (Step 1):

```python
{
    "title": str,
    "company": str,
    "location": str,
    "url": str, # Must be the canonical job URL
    "job_description": str,
    "source": str, # e.g., "greenhouse", "linkedin", "naukri"
    "external_job_id": Optional[str],
    "posted_at": Optional[str], # ISO format if available
    "raw_data": dict # The complete original payload from the source
}
```

## Error Handling and Fallback Logic

1. **ATS Polling Failure:** If an ATS endpoint fails (e.g., 404), log the error and continue. Do not fail the run.
2. **JobSpy Failure:** If `python-jobspy` encounters repeated blocking or IP bans on a specific platform (e.g., LinkedIn), trigger the corresponding Apify actor fallback for that platform for the remainder of the run.
3. **Partial Failures:** Continue processing jobs from successful sources even if one source fails entirely.
