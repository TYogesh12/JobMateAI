# JOB_DISCOVERY_PIPELINE_SPEC.md

Version: 1.1

## Purpose

Defines the production job discovery pipeline for JobMateAI.

## Pipeline Principles

1.  Supabase is the single source of truth.
2.  Notion is the human-facing dashboard.
3.  Validate before normalization.
4.  Normalize before evaluation.
5.  Evaluate before persistence.
6.  Deduplicate before persistence.
7.  Every stored job must include match_strength and match_reason.
8.  Preserve raw_data for traceability.

## Ingestion Layer

See `INGESTION_STRATEGY_SPEC.md` for full details.

1. **ATS Endpoints (Primary):** Greenhouse, Lever, Ashby
2. **Native Scraper (Secondary):** python-jobspy (LinkedIn, Naukri)
3. **Apify Actors (Fallback Only):** curious_coder/linkedin-jobs-scraper, crawlerbros/naukri-scraper

## Production Workflow

Candidate Profile ↓ Job Search Preferences ↓ Ingestion Layer (ATS/JobSpy/Apify) ↓ Standardized Dict ↓ Schema Validation ↓ Canonical Normalization ↓ In-Flight & DB Deduplication ↓ Deterministic Rule Engine ↓ LLM Evaluation Engine ↓ Persist to Supabase ↓ Rate-Limited Synchronize to Notion ↓ Execution Report

## Schema Validation

Required: - title - company - url - job_description - source

Reject records missing required fields.

## Change Log

### v1.2
-   Decoupled ingestion into `INGESTION_STRATEGY_SPEC.md` using ATS APIs and `python-jobspy`.
-   Downgraded Apify Actors to fallback status.
-   Reordered pipeline to place Deduplication before Rule Engine and Evaluation Engine to optimize costs.

### v1.1

-   Introduced Schema Validation before Normalization.
-   Clarified Job Evaluation Engine.
-   Validation → Normalization → Evaluation → Deduplication →
    Persistence.
