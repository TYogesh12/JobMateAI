# APIFY_ACTORS_SPEC.md

> [!WARNING]
> **FALLBACK STATUS ONLY**
> This specification has been downgraded. Apify actors are no longer the primary ingestion method due to compute costs and brittleness. See `INGESTION_STRATEGY_SPEC.md` for the primary ATS API and `python-jobspy` ingestion strategy. 

Version: 1.1 (Fallback Mode)

## Purpose

Define the approved Apify Actors, expected inputs and outputs, and execution policies to be used **ONLY** when the primary open-source aggregators (`python-jobspy`) encounter persistent IP bans, blocking, or aggressive DOM changes on target platforms.

This pipeline is for personal use. It is not part of the JobMate AI product implementation.

## Approved Actors

### LinkedIn

- Actor ID: `curious_coder/linkedin-jobs-scraper`
- Status: Approved
- Priority: Primary source
- Use case: Discover fresher and entry-level AI, ML, GenAI, LLM, NLP, and AI-focused software roles in India.

### Naukri

- Primary Actor ID: `crawlerbros/naukri-scraper`
- Fallback Actor ID : `epicscrapers/naukri-scraper`
- Status: Approved
- Priority: Primary source
- Use case: Discover India-focused fresher and entry-level AI, ML, GenAI, LLM, NLP, and AI-focused software roles.

## Future Sources

The following sources are not enabled for the MVP:

- Wellfound
- Greenhouse
- Lever
- Ashby
- Workday
- Direct company career pages

Do not search for or use additional Actors unless explicitly instructed.

## Actor Selection Rules

1. Use only the approved Actor for each source.
2. Do not search the Apify Store during normal execution.
3. Do not silently replace an approved Actor.
4. If an approved Actor is unavailable, report the failure and continue with other available approved sources.
5. Before a first controlled production run, inspect each Actor's current input and output schema.
6. Record any schema change that affects required pipeline fields.

## Search Inputs

The agent must read the latest Notion resources before constructing Actor inputs:

- `Candidate Profile — Thangella Yogesh`
- `Job Search Preferences`

The Notion preferences are the source of truth for:

- Target titles
- Preferred locations
- Fresher constraints
- Relevant technologies
- Deprioritized roles
- Any later additions or exclusions

### Search Title Families

Do not search only `AI Engineer`.

Search across relevant title families, including:

- AI Engineer
- AI Software Engineer
- Generative AI Engineer
- GenAI Engineer
- LLM Engineer
- Applied AI Engineer
- AI Application Engineer
- AI Platform Engineer
- Machine Learning Engineer
- ML Engineer
- NLP Engineer
- Agentic AI Engineer
- AI Solutions Engineer
- AI Developer
- Software Engineer — AI
- Software Engineer — ML
- AI Research Engineer
- Prompt Engineer
- AI Apprentice
- AI Graduate
- Graduate Engineer — AI/ML
- AI/ML Intern

Reasonable title variations and close synonyms are allowed.

### Locations

Use the current Notion preferences. Initial preferred locations are:

- Bangalore / Bengaluru
- Hyderabad
- Chennai
- Pune
- Remote — India

## Expected Output Fields

Each Actor should provide, where available:

- Job title
- Company
- Location
- Job URL
- External job identifier
- Full job description
- Posted date
- Source
- Employment type
- Experience information
- Work mode
- Raw source payload

The canonical Supabase schema does not require every source-specific field as a dedicated column. Preserve all source-specific data in `raw_data`.

## Required Fields for Pipeline Acceptance

A record must contain:

- `title`
- `company`
- `url`
- `job_description`
- `source`

Reject the record before normalization if any required field is missing or unusable.

## Source Field Mapping

### LinkedIn

Map Actor output into the canonical model:

- LinkedIn job title → `title`
- LinkedIn company → `company`
- LinkedIn location → `location`
- LinkedIn job URL → `url`
- LinkedIn job ID → `external_job_id`
- LinkedIn description → `job_description`
- LinkedIn posted date → `posted_at`
- Full original item → `raw_data`
- `source` → `linkedin`

### Naukri

Map Actor output into the canonical model:

- Naukri designation/title → `title`
- Naukri employer/company → `company`
- Naukri location → `location`
- Naukri job URL → `url`
- Naukri job ID → `external_job_id`
- Naukri JD/description → `job_description`
- Naukri posted date → `posted_at`
- Full original item → `raw_data`
- `source` → `naukri`

Field names may vary by Actor version. Inspect the live schema and map semantically, not by assumption.

## Data Quality Checks

Before a job proceeds:

1. Confirm title and company are not swapped.
2. Confirm URL matches the same title/company.
3. Confirm description belongs to the same listing.
4. Confirm location is plausible.
5. Confirm the job is not an obvious advertisement, training course, lead-generation post, or unrelated content.
6. Confirm the description is substantial enough for evaluation.

If identity cannot be verified confidently, mark the record for manual review and do not store it automatically.

## Retry and Failure Behavior

- Retry transient Actor failures up to 2 times.
- Do not retry authentication failures indefinitely.
- Do not switch Actors automatically.
- Continue with the remaining approved source if one source fails.
- Include source-specific failures in the execution report.

## Cost and Volume Controls

For the MVP:

- Prefer controlled searches over large broad scrapes.
- Limit the number of results per title/location combination.
- Avoid repeated searches that return the same recent jobs.
- Deduplicate before persistence.
- Preserve Actor run metadata in `raw_data` when available.

## Acceptance Criteria

This specification is satisfied when:

- Only approved Actors are used.
- Required fields are validated.
- Source payloads are preserved.
- Title/company mapping errors are caught.
- Failed Actors do not cause silent substitution.
- Output can be normalized into the existing Supabase `jobs` table.

## Actor Schema Policy

### Purpose

The actor input schemas documented in this specification are considered the **canonical interface** for normal pipeline execution.

The pipeline should invoke the configured Apify Actors directly using the documented input schema defined in this specification. During routine execution, the pipeline must **not** dynamically fetch the actor schema before every run.

## When `fetch-actor-details` Should Be Used

The `fetch-actor-details` tool is intended for validation and maintenance only.

It should be executed only in the following situations:

- Initial integration of a new Apify Actor.
- Evaluation of alternative Apify Actors.
- After an actor version upgrade.
- During schema compatibility validation.
- When this specification is intentionally updated.
- During manual debugging or troubleshooting.

It should **not** be executed as part of every scheduled or production pipeline run.

## Production Execution Policy

For all scheduled and production executions, the pipeline must:

1. Read the actor configuration from this specification.
2. Construct the actor input using the documented parameters.
3. Invoke the configured actor directly.
4. If the Primary Actor fails according to the Actor Failure Handling policy, invoke the configured Fallback Actor.
5. Skip dynamic schema discovery unless explicitly running a validation workflow.

The production pipeline should not depend on live schema retrieval before actor execution.

---

## Schema Change Management

If an actor changes its input schema or output format:

1. Detect the change during a validation workflow.
2. Update `APIFY_ACTORS_SPEC.md`.
3. Review and approve the changes.
4. Update the implementation if required.
5. Resume production execution using the revised specification.

Production execution should never silently adapt to undocumented actor schema changes.

---

## Design Rationale

This policy provides several architectural benefits:

- Reduces unnecessary MCP/API calls.
- Decreases pipeline latency.
- Eliminates an additional point of failure.
- Produces deterministic and repeatable executions.
- Ensures the implementation follows a reviewed specification rather than live metadata.
- Makes debugging significantly easier because actor behavior is version-controlled through documentation.

The Apify Actor specification serves as the stable contract between documentation and implementation. Validation workflows verify that contract, while production workflows execute against it.