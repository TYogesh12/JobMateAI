# Job Eligibility Rule Engine Specification

This document provides the design specification for the new **Rule Engine** stage in the Personal AI Job Discovery Pipeline. The goal of this engine is to deterministically eliminate obviously unsuitable jobs before they reach the expensive LLM-based Evaluation Engine, optimizing for a 2026 fresher profile specializing in GenAI/Agentic workflows.

## User Review Required

Please review the revised proposed rules (Experience, Seniority, Domain, Technology, Location, Employment Type) and the Rule Priority order. This is a critical design step to ensure we do not filter out false negatives or allow too many false positives to reach the Evaluation Engine.

---

## 1. Pipeline Architecture Updates

### Updated Pipeline Diagram

```mermaid
graph TD
    subgraph Ingestion Layer
        A1[ATS Endpoints]
        A2[JobSpy Scraper]
        A3[Apify Actors Fallback]
    end
    
    A1 --> B[Standardized Dict]
    A2 --> B
    A3 -. Fallback .-> B
    
    B --> C[Schema Validation]
    C --> D[Canonical Normalization]
    D --> E[In-Flight & DB Deduplication]
    E --> F{Rule Engine}
    
    F -- REJECT --> G[Drop / Log to Rejected Table]
    F -- ACCEPT / MANUAL_REVIEW --> H[LLM Evaluation Engine]
    
    H --> I[Persist to Supabase]
    I --> J[Rate-Limited Notion Sync]
```

### Evaluation Interaction
The Rule Engine acts as a highly efficient, deterministic gatekeeper.
- **REJECT:** The job is instantly dropped (or logged for metrics). It never consumes LLM tokens.
- **ACCEPT:** The job passes baseline constraints and proceeds to the semantic LLM Evaluation Engine.
- **MANUAL_REVIEW:** The job triggers a borderline rule, or lacks sufficient information to make a deterministic decision. It still proceeds to the Evaluation Engine, but the Evaluation Engine is explicitly prompted to scrutinize the borderline condition.

---

## 2. Rule Outcomes

Every rule execution must return a standardized object containing the final decision, a list of all rules triggered during the evaluation path (to improve auditability, debugging, and future tuning), and a deterministic explanation.

Example Outcome:
```json
{
  "Decision": "REJECT",
  "Triggered Rules": [
    "Schema Validation",
    "Experience Classification Rules",
    "Seniority Rules"
  ],
  "Reason": "Requires senior-level title."
}
```

**Handling Insufficient Information:**
The Rule Engine relies on three primary outcomes. We will not introduce an `INSUFFICIENT_INFORMATION` flag. Instead, any job description that lacks enough information to make a deterministic decision (e.g., missing experience requirements, unspecified employment type, or absent work mode) will default to **MANUAL_REVIEW**. This ensures that poorly structured job postings are not falsely rejected, but rather flagged for closer scrutiny by the LLM Evaluation Engine (and potentially human review), maintaining the deterministic nature of the Rule Engine while safeguarding against data loss.

---

## 3. Rule Precedence (Priority)

Rules are executed sequentially in order of computational efficiency and absolute exclusion. 

**Rule Execution Order:**
1. **Schema Validation**
2. **Experience Classification Rules**
3. **Seniority Rules**
4. **Employment Type Rules**
5. **Domain Rules**
6. **Technology Rules**
7. **Location Rules**
8. **Company Rules**
9. **Evaluation**

**Conflict Resolution and Precedence Policy:**
- `REJECT` > `MANUAL_REVIEW` > `ACCEPT`.
- Once a `REJECT` decision is reached by any rule in the chain, **no further rules are evaluated for that job**. The execution halts immediately, and the job is dropped.
- If a rule issues a `MANUAL_REVIEW`, execution continues through the remaining rules to catch any potential `REJECT` conditions. If the final state contains any `MANUAL_REVIEW` without a `REJECT`, the job proceeds to Evaluation flagged for review.
- `ACCEPT` simply allows the job to proceed to the next rule in the sequence.

---

## 4. Rule Categories & Matrices

### 4.1 Experience Classification Rules
*Design:* Rather than relying on simple, brittle regexes, this stage uses a semantic classification engine to parse and categorize experience requirements before mapping to outcomes.

**Semantic Categories:**
- **FRESHER / ENTRY_LEVEL / PREFERRED_NOT_REQUIRED / 0-2 YEARS:** -> `ACCEPT`
- **AMBIGUOUS / NOT_SPECIFIED / EQUIVALENT_PROJECTS:** -> `MANUAL_REVIEW`
- **TWO_PLUS_MANDATORY / 3+ YEARS:** -> `REJECT`

**Handling Conflicting Requirements:**
If a job posting contains conflicting experience requirements (e.g., "Freshers may apply" AND "Minimum 2 years of experience required"), the semantic parser must follow a deterministic conflict resolution strategy:
- **Favor Inclusivity:** Contradictory statements should map to the `AMBIGUOUS` category (resulting in `MANUAL_REVIEW`) rather than causing a strict `REJECT`. This ensures inconsistent JDs are sent to the LLM for human-like reasoning instead of resulting in false negatives.

### 4.2 Seniority Rules
*Based on Title parsing.*
- **REJECT:** Senior, Staff, Principal, Lead, Manager, Architect, Director, Head, VP.
- **ACCEPT:** Lack of seniority prefixes, "Junior", "Associate", "Graduate", "Entry Level".

### 4.3 Employment Type Rules
- **ACCEPT:** Full Time, Graduate Program.
- **MANUAL_REVIEW:** Internship, Apprentice, Contract, Freelance. 
- **REJECT:** Part Time.

### 4.4 Domain Rules
*Based on Title and Description keywords.*

- **ACCEPT:** AI, ML, LLM, NLP, GenAI, Agentic AI, Applied AI, Generative AI, Computer Vision.
- **MANUAL_REVIEW:** Data Science, Data Analytics.
- **REJECT:** SAP, Salesforce, QA, Testing, Embedded, Networking, Support, BPO, DevOps-only.

**Design Note:**
Machine Learning Engineer roles should not be classified solely based on the job title. The Rule Engine must evaluate both the title and the job description before assigning a decision. If the description contains modern AI technologies or responsibilities such as LLMs, Generative AI, RAG, LangChain, LangGraph, Agentic AI, Prompt Engineering, Vector Databases, Hugging Face, AI Agents, or AI application development, the role should be treated as an AI/ML role rather than a traditional Machine Learning role. Traditional Machine Learning Engineer roles focused primarily on predictive modeling, classical ML, statistical modeling, or data analytics without meaningful GenAI or AI application development indicators should continue through the existing Rule Engine logic.

### 4.5 Technology Rules
*Based on Job Description keywords.*
- **ACCEPT (Core):** Python, LangChain, LangGraph, RAG, FastAPI, LLMs. 
- **ACCEPT (Preferred/Nice-to-have):** Agentic AI, Hugging Face, Supabase, Next.js, React, Docker.
- **REJECT (Unrelated):** Reject **only** when the job is clearly centered on unrelated technologies and lacks AI/Python/ML indicators. Technology evaluation should be based on the overall context of the job description, rather than the isolated presence of keywords. For example, a role mentioning Java or .NET alongside Python and AI responsibilities will **not** be rejected. Otherwise, let the Evaluation Engine decide.

### 4.6 Location Rules
*Based on Candidate Preferences.*
- **ACCEPT:** Remote India, Bangalore / Bengaluru, Hyderabad, Pune, Chennai.
- **MANUAL_REVIEW:** Other India, Worldwide Remote.
- **REJECT:** Onsite Outside India.

### 4.7 Company Rules
- **v1.0:** No filtering. Reserved for future.

---

## 5. Recommended Decision Tree (Per Job)

1. Does Experience Classification parser return TWO_PLUS_MANDATORY? 
   - Yes -> **REJECT**
2. Does `Title` contain Senior/Lead/Manager? 
   - Yes -> **REJECT**
3. Is `Employment Type` Part-Time? 
   - Yes -> **REJECT**
4. Does `Description/Title` mandate purely SAP/Salesforce/Support? 
   - Yes -> **REJECT**
5. Is the job clearly centered on unrelated tech (Java/.NET) lacking meaningful AI/Python indicators?
   - Yes -> **REJECT**
6. Is `Location` Onsite Outside India? 
   - Yes -> **REJECT**
7. Does Experience Classification parser return AMBIGUOUS/NOT_SPECIFIED OR `Domain` is Data Analytics OR `Employment Type` is Contract?
   - Yes -> **MANUAL_REVIEW** 
8. Else -> **ACCEPT** (Pass to Evaluator)

---

## 6. Future Extensibility

To ensure the Rule Engine does not require a complete architectural rewrite as new constraints emerge, the engine should be built using a **Configuration-Driven Rule Interface**. 

Future support for:
- **Salary filters:** Extract salary regex, compare against a threshold config.
- **Visa sponsorship:** Regex for "visa sponsorship available" -> triggers an `ACCEPT` override for international roles.
- **Company reputation / Layoffs:** Implement Blacklists/Whitelists once company rules v2.0 is launched.

---

## 7. Risks & Recommendations

### Risks
1. **False Positives in Seniority:** A company might name a role "Manager of AI" which actually means managing AI models, not people, or "Senior" might be in the company name. Title parsing must be exact and context-aware.

### Recommendations
1. **Implement a "Dry Run" Logging Mode:** Before enforcing the Rule Engine in production, run it in shadow mode. Have it log its `REJECT` decisions to a separate database table while still passing the jobs to the LLM. Compare the Rule Engine's rejects against the LLM's `Low` matches to tune the rules.
