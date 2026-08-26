from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field

class ParsedCandidateProfile(BaseModel):
    """Structured representation of a candidate's resume/profile."""
    candidate_name: str
    graduation_year: int = 2026
    experience_years: float = 0.0  # 0 for fresher
    is_fresher: bool = True
    
    # Skills & Technologies
    primary_skills: List[str] = Field(default_factory=list)  # e.g., Python, LangChain, LangGraph, RAG
    secondary_skills: List[str] = Field(default_factory=list)
    
    # Experience & Projects Evidence
    projects: List[str] = Field(default_factory=list)
    internships: List[str] = Field(default_factory=list)
    education: str = "B.Tech"
    raw_profile_text: str = ""

class ParsedSearchPreferences(BaseModel):
    """Structured representation of a candidate's job hunting targets."""
    target_titles: List[str] = Field(default_factory=lambda: ["AI Engineer", "ML Engineer", "Generative AI Engineer", "AI Developer"])
    preferred_locations: List[str] = Field(default_factory=lambda: ["India", "Bangalore", "Hyderabad", "Pune", "Chennai", "Remote"])
    work_modes: List[str] = Field(default_factory=lambda: ["Onsite", "Hybrid", "Remote"])
    min_ctc: Optional[str] = None
    expected_ctc: Optional[str] = None
    deprioritized_roles: List[str] = Field(default_factory=lambda: ["Senior", "Staff", "Lead", "Principal", "Manager", "SAP", "Salesforce"])
    raw_preferences_text: str = ""

class UserNotionConfig(BaseModel):
    """Bring Your Own Notion (BYON) configuration."""
    user_id: str = "default_user"
    notion_api_key: str
    notion_jobs_db_id: str
    notion_profile_page_id: str
    notion_preferences_page_id: str
    notion_metrics_page_id: Optional[str] = None

class UserProfile(BaseModel):
    """Full user profile in the multi-user architecture."""
    user_id: str
    email: Optional[str] = None
    parsed_profile: Optional[ParsedCandidateProfile] = None
    search_preferences: Optional[ParsedSearchPreferences] = None
    notion_config: Optional[UserNotionConfig] = None
    
    # Autonomous Scheduling & BYOK
    gemini_api_key: Optional[str] = None
    target_strong_quota: int = 10
    schedule_times: List[str] = Field(default_factory=lambda: ["09:00", "13:00", "17:00", "21:00"])
