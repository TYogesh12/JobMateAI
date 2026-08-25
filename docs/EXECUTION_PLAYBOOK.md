# EXECUTION_PLAYBOOK.md

Version: 1.0 (Personal Job Discovery MVP)

## Purpose

Define the exact repeatable procedure Antigravity should follow for each personal job discovery run.

## Preconditions

Confirm access to:

- Apify MCP
- Supabase MCP
- Notion MCP

Confirm these resources exist:

- Supabase `public.jobs`
- Notion Candidate Profile
- Notion Job Search Preferences
- Notion Jobs Dashboard
- Notion Applications
- Notion Summary Metrics

Do not recreate existing resources.

## Approved Sources

- LinkedIn: `curious_coder/linkedin-jobs-scraper`
- Naukri: `crawlerbros/naukri-scraper`

Do not use other Actors unless explicitly instructed.

## Execution Order

### Step 1 — Read Candidate Profile

Read the complete:

`Candidate Profile — Thangella Yogesh`

Capture:

- Fresher status
- Graduation year
- Skills
- Projects
- Internships
- Contract exposure
- Education
- Certifications
- Resume evidence

Do not modify the profile.

### Step 2 — Read Job Search Preferences

Read:

`Job Search Preferences`

Capture:

- Target titles
- Preferred locations
- Experience constraints
- Relevant domains
- Deprioritized roles
- Any newly added preferences

Do not modify the preferences.

### Step 3 — Build Search Plan

Construct controlled searches across approved role families and preferred locations.

Do not search only `AI Engineer`.

Prioritize entry-level, graduate, apprentice, intern, and fresher roles.

Strongly filter out:

- 2+ years mandatory
- Senior
- Staff
- Lead
- Principal
- Manager

### Step 4 — Execute Ingestion Layer

Follow the strategy defined in `INGESTION_STRATEGY_SPEC.md`:

1.  Poll ATS Endpoints (Greenhouse, Lever, Ashby) for target companies.
2.  Run `python-jobspy` for broad boards (LinkedIn, Naukri).
3.  If `python-jobspy` fails due to blocking, fallback to Apify Actors (as defined in `APIFY_ACTORS_SPEC.md`).

Transform all outputs into the `Standardized Dict` schema.

### Step 5 — Schema Validation

For each raw job, require:

- title
- company
- url
- job_description
- source

Reject records missing required fields.

Also verify:

- Title/company are not swapped.
- URL matches the same listing.
- Description belongs to the same job.
- Description is substantial enough for evaluation.

### Step 6 — Canonical Normalization

Normalize into the existing Supabase shape:

- `title`
- `company`
- `location`
- `url`
- `job_description`
- `source`
- `external_job_id`
- `posted_at`
- `scraped_at`
- `created_at`
- `raw_data`

Preserve the original raw payload unchanged in `raw_data`.

### Step 7 — Deduplication (In-Flight & DB)

Check for existing records both in the current run's dataset (in-flight) and in the Supabase database.

Check, in order:

1. Same `source + external_job_id`
2. Same Canonical URL
3. Same company + title + location

Discard jobs that already exist to avoid downstream processing costs.

### Step 8 — Deterministic Rule Engine

Pass the deduplicated novel jobs through the Rule Engine (see `RULE-ENGINEv1.0.MD`).

1. `REJECT`: Drop the job immediately.
2. `ACCEPT`: Pass to Evaluation Engine.
3. `MANUAL_REVIEW`: Pass to Evaluation Engine with an explicit flag to scrutinize.

### Step 9 — LLM Evaluation Engine

Use the latest Candidate Profile and Job Search Preferences to evaluate jobs that passed the Rule Engine.

Evaluate:

- Fresher eligibility
- Role relevance
- Technical fit
- Project alignment
- Internship/contract evidence

Assign:

- Strong
- Medium
- Low

Generate a concise evidence-based `match_reason`.

### Step 10 — Persist to Supabase

Only validated, normalized, deduplicated, and evaluated jobs may be written.

Populate:

- All canonical fields
- `match_strength`
- `match_reason`

Use upsert behavior.

### Step 11 — Rate-Limited Synchronize to Notion

Create or update the corresponding Jobs Dashboard row.

**CRITICAL:** Enforce a 350ms delay per row to respect Notion's 3 requests-per-second API limit.

New jobs receive:

`Status = New`

### Step 12 — Refresh Summary Metrics

Update actual counts for:

- Total jobs
- New
- Strong
- Medium
- Low
- Shortlisted
- Applied
- Interviews
- Offers
- Rejections

### Step 13 — Report

Return:

- Sources searched (ATS, JobSpy, Apify Fallback)
- Search queries used
- Jobs retrieved
- Jobs rejected by validation
- Jobs dropped as duplicates
- Jobs rejected by Rule Engine
- Jobs inserted
- Jobs updated
- Strong/Medium/Low counts
- Top strong matches
- Ingestion failures (ATS / JobSpy / Apify)
- Supabase failures
- Notion sync failures
- Records requiring manual review

## Failure Handling

### Actor Failure Handling

During execution:

- Record the Primary Actor used.
- Record whether a retry occurred.
- Record whether the Fallback Actor was invoked.
- Record the final actor that produced the dataset.

If all actors fail:

- Log the failure.
- Skip the affected source.
- Continue processing remaining sources.
- Include the failure in the execution summary.

### Supabase Fails

- Stop persistence.
- Do not write jobs only to Notion.
- Preserve the run summary and raw dataset references.
- Retry in a later run.

### Notion Fails

- Continue Supabase persistence.
- Mark Notion sync as pending.
- Retry later from Supabase.

### Candidate Profile or Preferences Unavailable

- Stop the discovery run.
- Do not evaluate or store new jobs.
- Report the inaccessible resource.

### Description Missing

- Reject automatic storage.
- Mark for manual review only if title/company/URL are otherwise valid.

## Idempotency

Repeated execution with the same source data must not create duplicates.

Every step must be safe to rerun.

## Manual Review Triggers

Require manual review when:

- Company/title mapping is uncertain.
- Job description conflicts with URL.
- Experience eligibility is ambiguous.
- External job ID is unavailable and duplicate detection is uncertain.
- Match classification cannot be supported with evidence.

## Completion Criteria

A run is complete only when:

- Accessible approved sources were searched.
- Every stored job passed validation, normalization, evaluation, and deduplication.
- Supabase is updated.
- Notion is synchronized or explicitly marked pending.
- A transparent execution report is returned.
