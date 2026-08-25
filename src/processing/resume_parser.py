import logging
from typing import Dict, Any, Optional
from google import genai
from google.genai import types
from pydantic import BaseModel, Field
from src.config import config
from src.schemas.user import ParsedCandidateProfile, ParsedSearchPreferences

logger = logging.getLogger("security.resume_parser")
client = genai.Client(api_key=config.GEMINI_API_KEY)

class StructuredResumeExtraction(BaseModel):
    candidate_name: str
    graduation_year: Optional[int] = Field(description="Year of college graduation (e.g. 2026, 2025)")
    total_fulltime_experience_years: float = Field(description="Years of FULL-TIME professional experience. 0.0 for students/graduates/freshers. Internships do NOT count as full-time.")
    is_fresher: bool = Field(description="True if graduating in current/upcoming year or has 0 years full-time experience")
    
    # Skills extracted
    primary_skills: list[str] = Field(description="Core technical skills, e.g. Python, LangGraph, RAG, FastAPI")
    
    # Inferred Job Search Targets
    inferred_target_titles: list[str] = Field(description="Optimal job titles matching candidate's stack (e.g. AI Engineer, GenAI Developer, Python Backend)")
    recommended_experience_ceiling: int = Field(default=2, description="Max years of experience job postings can ask for before being filtered out")
    preferred_locations: list[str] = Field(default_factory=lambda: ["India", "Remote", "Bangalore", "Hyderabad"])

def parse_raw_resume_text(resume_text: str) -> ParsedCandidateProfile:
    """
    Parses arbitrary raw resume text (from PDF, Word, or plain text) into a structured profile
    with exact experience calculation and inferred target titles.
    """
    prompt = f"""
    You are an expert technical recruiter and resume intelligence parser.
    Analyze the following raw resume text and extract structured profile data.

    CRITICAL RULES FOR EXPERIENCE CALCULATION:
    1. Graduation Year: Look for B.Tech/B.E/B.S graduation dates (e.g. "2022 - 2026" -> graduation_year: 2026).
    2. Fresher Classification: If the candidate is currently in college, graduating in 2025/2026, or has only internships/projects, total_fulltime_experience_years MUST be 0.0 and is_fresher MUST be True.
    3. Target Titles: Infer 3-5 high-relevance job titles matching their exact skill stack (e.g., if skills are Python, LangChain, LLMs -> ["AI Engineer", "Generative AI Engineer", "AI Agent Developer"]).

    RAW RESUME TEXT:
    {resume_text[:6000]}
    """
    
    try:
        response = client.models.generate_content(
            model='gemini-3.6-flash',
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=StructuredResumeExtraction,
                temperature=0.0
            )
        )
        
        extracted = StructuredResumeExtraction.model_validate_json(response.text)
        logger.info(f"Successfully parsed resume for {extracted.candidate_name}: Fresher={extracted.is_fresher}, Exp={extracted.total_fulltime_experience_years} yrs, Titles={extracted.inferred_target_titles}")
        
        return ParsedCandidateProfile(
            candidate_name=extracted.candidate_name,
            graduation_year=extracted.graduation_year or 2026,
            experience_years=extracted.total_fulltime_experience_years,
            is_fresher=extracted.is_fresher,
            primary_skills=extracted.primary_skills,
            raw_profile_text=resume_text
        )
    except Exception as e:
        logger.error(f"Failed to parse resume text: {e}")
        # Deterministic fallback
        return ParsedCandidateProfile(
            candidate_name="Candidate",
            graduation_year=2026,
            experience_years=0.0,
            is_fresher=True,
            primary_skills=["Python", "AI", "ML"],
            raw_profile_text=resume_text
        )
