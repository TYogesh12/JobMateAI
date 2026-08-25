# DATABASE_SPEC.md

Version: 1.2

## Purpose

Defines the canonical production database model used by JobMateAI.

## Production Jobs Table

  Column            Purpose
  ----------------- --------------------------------
  id                Primary key
  title             Canonical job title
  company           Company name
  location          Original location
  url               Application URL
  job_description   Full job description
  source            linkedin / naukri
  external_job_id   Source identifier
  posted_at         Job posting timestamp
  scraped_at        Scrape timestamp
  created_at        Insert timestamp
  raw_data          Original actor payload (JSONB)
  match_strength    Strong / Medium / Low
  match_reason      Evidence-based explanation

## Data Flow

Raw Payload ↓ Schema Validation ↓ Canonical Normalization ↓ Job
Evaluation ↓ Deduplication ↓ Persist

## Schema Validation

Required fields: - title - company - url - job_description - source

Reject invalid records before normalization.

## Normalization

-   Standardize company names where needed.
-   Normalize locations without overwriting original values.
-   Keep raw_data unchanged.
-   Produce canonical values for evaluation.

## Evaluation

Runs only after successful validation and normalization.

## Deduplication Priority

1.  source + external_job_id
2.  url
3.  company + title + location

## Notes

The current production schema is the canonical schema. New columns
should only be added when justified by downstream querying or analytics,
since rich source-specific fields remain preserved in raw_data.

## Change Log

### v1.2

-   Updated to match actual Supabase schema.
-   Removed assumed columns not present in production.
-   Moved Schema Validation before Normalization.
-   Clarified canonical data flow.
