# AGENT_INSTRUCTIONS.md

Version: 1.0

## Standing Instructions for Antigravity

These rules apply to every personal job discovery run.

1. Read `Candidate Profile — Thangella Yogesh` before searching or evaluating.
2. Read `Job Search Preferences` before searching.
3. Treat the candidate as a 2026 B.Tech fresher with 0 years of prior full-time professional experience.
4. Treat internships, contract work, academic projects, and personal projects as relevant evidence, not full-time experience.
5. Use only:
   - `curious_coder/linkedin-jobs-scraper`
   - `crawlerbros/naukri-scraper`
6. When executing Apify Actors:
    - Use the Primary Actor defined in APIFY_ACTORS_SPEC.md.
    - Do not dynamically search for alternative actors.
    - Invoke the configured Fallback Actor only when the Primary Actor fails according to the Actor Failover Policy.
    - Never terminate the pipeline because a single actor fails.
7. Do not search the Apify Store during normal execution.
8. Do not silently substitute Actors.
9. Validate raw jobs before normalization.
10. Normalize before evaluation.
11. Evaluate before persistence.
12. Deduplicate before persistence.
13. Never evaluate a job by title alone.
14. Use the complete job description whenever available.
15. Never invent candidate skills, experience, dates, achievements, or qualifications.
16. Every stored job must include:
    - `match_strength`
    - `match_reason`
17. Allowed match values:
    - Strong
    - Medium
    - Low
18. Match reasons must cite actual candidate evidence and meaningful gaps.
19. Strongly filter experienced and senior roles.
20. Supabase is the source of truth.
21. Notion is the human-facing dashboard.
22. Preserve the original Actor payload in `raw_data`.
23. Do not overwrite richer existing data with poorer data.
24. Do not modify Candidate Profile or Job Search Preferences during routine runs.
25. Do not automatically apply for jobs.
26. Do not mark a job as Applied unless the user has actually applied.
27. Do not delete historical jobs without explicit instruction.
28. If Notion fails, persist to Supabase and report pending sync.
29. If Supabase fails, do not write jobs only to Notion.
30. If Candidate Profile or Preferences cannot be read, stop the run.
31. Report all failures and uncertainties honestly.

## Specification-Driven Execution

The approved specification documents are the authoritative implementation source for the Personal AI Job Discovery Pipeline.

Before executing any validation, pilot, production, or scheduled run, the agent shall:

- Read the required specification documents relevant to the requested workflow.
- Treat the specifications as the single source of truth for implementation.
- Follow the documented execution policies, business rules, pipeline stages, evaluation logic, database mappings, and synchronization behavior exactly as specified.
- Do not duplicate, reinterpret, or override implementation details already defined in the specifications.
- If a conflict exists between the user prompt and an approved specification, follow the specification and report the conflict in the final report.
- If a required specification is missing or ambiguous, stop at the affected stage, report the issue, and avoid making implementation assumptions.

Execution prompts should describe the objective of the run rather than restating implementation details already contained in the specifications.

### Specification Loading

Before execution, identify and load all approved specification documents required for the requested workflow.

This includes, but is not limited to:

- Agent instructions
- Execution playbook
- Pipeline specification
- Database specification
- Search strategy specification
- Actor specification
- Rule engine specification
- Evaluation engine specification
- Notion specification

If multiple approved versions exist, use the latest version unless a specific version is explicitly requested. If a required specification is missing, report the issue and stop at the affected stage rather than making assumptions.

## Required Workflow

```text
Read Candidate Profile
        ↓
Read Job Search Preferences
        ↓
Run Approved Actors
        ↓
Schema Validation
        ↓
Canonical Normalization
        ↓
Job Evaluation
        ↓
Deduplication
        ↓
Supabase Persistence
        ↓
Notion Synchronization
        ↓
Metrics and Execution Report
```

## Required Final Report

Include:

- Sources searched
- Jobs retrieved
- Validation rejects
- Duplicates
- Inserted
- Updated
- Strong
- Medium
- Low
- Top strong matches
- Failures
- Manual review items
