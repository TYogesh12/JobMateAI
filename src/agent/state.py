from typing import TypedDict, List, Dict, Any, Optional
from langchain_core.messages import BaseMessage
from src.schemas.job import JobRecord
from src.schemas.user import UserNotionConfig

class JobDiscoveryState(TypedDict):
    # Multi-tenant and Session context
    user_id: str
    session_id: str
    user_notion_config: Optional[UserNotionConfig]
    
    # Conversational messages
    messages: List[BaseMessage]
    
    # Target preferences & profile
    candidate_profile: str
    search_preferences: str
    search_queries: List[str]
    target_locations: List[str]
    
    # Pipeline data streams
    raw_jobs: List[Dict[str, Any]]
    validated_jobs: List[JobRecord]
    novel_jobs: List[JobRecord]
    evaluated_jobs: List[JobRecord]
    
    # Execution metrics & audit
    metrics: Dict[str, Any]
    errors: List[str]
    
    # Human-in-the-loop triggers
    requires_user_clarification: bool
    clarification_prompt: Optional[str]
