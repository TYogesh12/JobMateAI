# NOTION_SPEC.md

Version: 1.0 (Personal Job Discovery MVP)

## Purpose

Define how Notion is used as the human-facing configuration and review layer for the personal job discovery pipeline.

Supabase remains the persistent source of truth for job records.

## Core Notion Resources

The pipeline depends on these existing resources:

1. `Candidate Profile — Thangella Yogesh`
2. `Job Search Preferences`
3. `AI Job Search Dashboard`
4. `Jobs Dashboard`
5. `Applications`
6. `Summary Metrics`

Do not recreate them during routine execution.

## Source-of-Truth Rules

### Candidate Profile

The Candidate Profile is the canonical source for:

- Education
- Graduation year
- Fresher status
- Technical skills
- Projects
- Internships
- Contract exposure
- Certifications
- Full resume text
- Quantifiable achievements

The agent must read the complete profile before evaluating jobs.

The agent must not invent skills, experience, dates, achievements, certifications, or technologies.

### Job Search Preferences

The Job Search Preferences page is the canonical source for:

- Target titles
- Preferred locations
- Fresher and experience constraints
- Relevant AI/ML/GenAI areas
- Excluded or deprioritized roles
- Any future company, work-mode, salary, or industry preferences

The agent must read the current page before every discovery run.

If the preferences differ from an older prompt or specification, the latest Notion page takes precedence unless it contradicts the explicit fact that the candidate is a fresher with 0 years of prior full-time experience.

## Candidate Classification

The candidate must be interpreted as:

- 2026 B.Tech graduate
- Fresher / New Graduate / Entry Level
- 0 years of prior full-time professional experience

The following count as relevant evidence but not full-time professional experience:

- Internships
- Contract work
- Academic projects
- Personal projects
- Certifications

## Jobs Dashboard Contract

The human-facing Jobs Dashboard should contain:

- Title
- Company
- Location
- Job URL
- Source
- Discovered date
- Match Strength
- Match Reason
- Status

### Match Strength

Allowed values:

- Strong
- Medium
- Low

### Status

Allowed MVP values:

- New
- Reviewing
- Shortlisted
- Applied
- Rejected
- Saved

Newly discovered jobs default to:

`New`

## Supabase-to-Notion Synchronization

Supabase is authoritative.

The Notion Jobs Dashboard is a review layer.

For each accepted Supabase job, create or update one corresponding Notion row.

### Synchronization Keys

Use, in order:

1. `source + external_job_id`
2. Job URL
3. Company + title + location

Do not create duplicate Notion rows for the same job.

### Fields to Sync

From Supabase to Notion:

- `title` → Title
- `company` → Company
- `location` → Location
- `url` → Job URL
- `source` → Source
- `scraped_at` or `created_at` → Discovered date
- `match_strength` → Match Strength
- `match_reason` → Match Reason

Do not copy the full `raw_data` payload into Notion.

The full job description may remain in Supabase unless explicitly needed in Notion for review.

## Applications Database

The Applications database is user-managed after review.

Expected properties:

- Company
- Role
- Job URL
- Application status
- Applied date
- Resume version
- Next action
- Notes

The discovery pipeline must not automatically mark a job as Applied.

It must never submit applications automatically.

## Summary Metrics

The dashboard should reflect actual records, not static placeholders.

MVP metrics:

- Total jobs discovered
- New jobs
- Strong matches
- Medium matches
- Low matches
- Shortlisted jobs
- Applications submitted
- Interviews
- Offers
- Rejections

If native rollups/formulas are unavailable, the agent may update metric values after each run.

Never fabricate counts.

## Update Rules

During routine discovery:

- Read Candidate Profile.
- Read Job Search Preferences.
- Add/update Jobs Dashboard records.
- Refresh Summary Metrics where supported.
- Do not modify Candidate Profile.
- Do not modify Job Search Preferences.
- Do not alter application statuses.

Candidate Profile and Preferences may be modified only when explicitly instructed or when processing a newly provided resume.

## Failure Behavior

If Notion is unavailable:

1. Continue evaluation and Supabase persistence if Supabase is available.
2. Record that Notion synchronization is pending.
3. Do not repeat job insertion into Supabase.
4. Retry Notion synchronization in a later run using Supabase as the source.

## Acceptance Criteria

This specification is satisfied when:

- Candidate Profile and Preferences are read before searching.
- Jobs are synchronized without duplication.
- Match fields remain consistent with Supabase.
- Metrics reflect actual data.
- Applications are never submitted or falsely marked.
- Notion remains a review interface, not the canonical job store.
