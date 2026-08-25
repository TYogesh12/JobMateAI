import re
import logging
from typing import Tuple, List
from src.schemas.job import JobRecord

logger = logging.getLogger(__name__)

SENIOR_TITLES = r"\b(senior|sr|lead|principal|staff|manager|architect|director|head|vp)\b"
REJECTED_DOMAINS = r"\b(sap|salesforce|qa automation|bpo|manual testing|devops engineer)\b"
HARD_EXPERIENCE_EXP = r"\b([3-9]|\d{2})\+?\s*(?:years?|yrs?)\b"

def evaluate_rules(job: JobRecord) -> Tuple[str, List[str], str]:
    """
    Returns (Decision, TriggeredRules, Reason)
    Decision can be REJECT, MANUAL_REVIEW, or ACCEPT.
    """
    title_lower = job.title.lower()
    desc_lower = job.job_description.lower()
    triggered_rules = []
    
    # 0. Missing Description Check
    if not job.job_description.strip():
        triggered_rules.append("Missing Description Rules")
        return "MANUAL_REVIEW", triggered_rules, "Missing job description."

    # 1. Location Rules (Reject Onsite outside target regions / India)
    loc_lower = (job.location or "").lower()
    if loc_lower and not any(k in loc_lower for k in ["india", "bangalore", "bengaluru", "hyderabad", "pune", "chennai", "remote", "worldwide", "anywhere", "gurgaon", "noida", "mumbai", "delhi", "telecommute"]):
        triggered_rules.append("Location Rules")
        return "REJECT", triggered_rules, f"Location '{job.location}' outside target regions."
        
    # 2. Seniority Check (Title based)
    if re.search(SENIOR_TITLES, title_lower):
        triggered_rules.append("Seniority Rules")
        return "REJECT", triggered_rules, "Requires senior-level title."
        
    # 3. Excluded Domain Check
    if re.search(REJECTED_DOMAINS, title_lower) and not any(k in desc_lower for k in ["llm", "rag", "agent", "genai"]):
        triggered_rules.append("Domain Rules")
        return "REJECT", triggered_rules, "Non-target domain."
        
    # 4. High Experience Check (3+ years mandatory)
    if re.search(HARD_EXPERIENCE_EXP, desc_lower) and "0-" not in desc_lower and "fresher" not in desc_lower:
        triggered_rules.append("Experience Rules")
        return "REJECT", triggered_rules, "Mandates 3+ years experience."
        
    # 5. Ambiguous / Contract / Internships
    if any(k in desc_lower for k in ["intern", "apprentice", "contract", "stipend"]):
        triggered_rules.append("Employment Type Rules")
        return "MANUAL_REVIEW", triggered_rules, "Ambiguous or non-full-time role."
        
    return "ACCEPT", triggered_rules, "Passed deterministic rules."
