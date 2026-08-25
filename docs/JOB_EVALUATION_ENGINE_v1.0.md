# JOB_EVALUATION_ENGINE.md

Version: 1.0 (MVP)

## Purpose

Define how JobMateAI evaluates discovered jobs before storing them in
Supabase.

## Principles

1.  Evaluate before persistence.
2.  Favor precision over recall.
3.  Never infer skills absent from the Candidate Profile.
4.  Use the full job description, not the title alone.
5.  Generate an explainable decision.

## Inputs

-   Candidate Profile (Notion)
-   Job Search Preferences (Notion)
-   Normalized Job Object
-   Raw Job Description

## Output

Every accepted job MUST contain: - match_strength - match_reason

## Evaluation Pipeline

``` text
Normalized Job
      │
Schema Valid
      │
Read Candidate Profile
      │
Read Preferences
      │
Technical Skill Match
      │
Experience Eligibility
      │
Location & Work Mode
      │
Role Relevance
      │
Final Decision
      │
Strong / Medium / Low
```

## Candidate Profile

Use only documented evidence: - Skills - Projects - Education - Tools -
Certifications (if any)

Do not invent experience.

## Role Eligibility

Prioritize: - AI Engineer - GenAI Engineer - ML Engineer - LLM
Engineer - AI Agent Engineer - Applied AI - Data Scientist - NLP
Engineer - AI Research Intern - ML Intern - AI Apprentice

Accept adjacent roles if technical overlap is high.

## Fresher Rules

Prefer: - Fresher - 0 years - 0-1 years - Graduate programs -
Apprenticeships - Internships

Reject by default: - 3+ years mandatory - Senior / Lead / Staff /
Principal

## Technical Matching

Compare job description against: - Python - SQL - Machine Learning -
Deep Learning - LLMs - RAG - AI Agents - LangChain / ADK / agent
frameworks - FastAPI - Vector databases - Git

Use semantic similarity rather than exact keywords where possible.

## Project Matching

Increase confidence when the job aligns with demonstrated projects.

## Match Strength

### Strong

-   Fresher eligible
-   High skill overlap
-   Strong project relevance

### Medium

-   Eligible but some skill gaps
-   Learnable technologies

### Low

-   Weak overlap
-   Significant experience gap
-   Different career track

## Match Reason

Produce 2-5 concise evidence-based bullets. Example: - Python and
FastAPI align with profile. - RAG project demonstrates relevant
experience. - Fresher eligible. - Missing Kubernetes experience.

## Rejection Rules

Reject if: - Missing required schema fields - Duplicate - Clearly
unrelated domain - Mandatory experience exceeds fresher profile

## Persistence

Only after evaluation: 1. Set match_strength 2. Set match_reason 3.
Write to Supabase 4. Sync to Notion

## Future Versions

v1.1 Semantic scoring v1.2 LLM confidence v1.3 Resume tailoring v2.0
Hybrid evaluation engine

## Changelog

v1.0 Initial MVP evaluation specification.
