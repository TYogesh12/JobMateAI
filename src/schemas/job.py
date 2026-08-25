from typing import Optional, Dict, Any
from pydantic import BaseModel, Field

class StandardizedDict(BaseModel):
    title: str
    company: str
    location: str
    url: str
    job_description: str
    source: str
    external_job_id: Optional[str] = None
    posted_at: Optional[str] = None
    raw_data: Dict[str, Any] = Field(default_factory=dict)

class LLMEvalResult(BaseModel):
    match_strength: str = Field(description="Must be Strong, Medium, or Low")
    match_reason: str = Field(description="2-4 concise bullets citing candidate profile evidence")

class JobRecord(BaseModel):
    title: str
    company: str
    location: str
    url: str
    job_description: str
    source: str
    external_job_id: Optional[str] = None
    posted_at: Optional[str] = None
    raw_data: Dict[str, Any] = Field(default_factory=dict)
    
    # Enrichment fields
    match_strength: Optional[str] = None
    match_reason: Optional[str] = None
    status: str = "New"
    
    # Multi-tenant and resilient sync tracking
    user_id: str = "default_user"
    session_id: Optional[str] = None
    notion_synced: bool = False
