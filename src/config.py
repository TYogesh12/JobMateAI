import os
from typing import Optional
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

class Config:
    # Notion Configuration
    NOTION_API_KEY: str = os.getenv("NOTION_API_KEY", "")
    NOTION_JOBS_DB_ID: str = os.getenv("NOTION_JOBS_DB_ID", "")
    NOTION_PROFILE_PAGE_ID: str = os.getenv("NOTION_PROFILE_PAGE_ID", "")
    NOTION_PREFERENCES_PAGE_ID: str = os.getenv("NOTION_PREFERENCES_PAGE_ID", "")
    NOTION_METRICS_PAGE_ID: str = os.getenv("NOTION_METRICS_PAGE_ID", "")

    # Supabase Configuration
    SUPABASE_URL: str = os.getenv("SUPABASE_URL", "")
    SUPABASE_SERVICE_ROLE_KEY: str = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "")

    # LLM Configuration
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")

    # Apify Configuration
    APIFY_API_TOKEN: str = os.getenv("APIFY_API_TOKEN", "")

    # Proxy Configuration
    ROTATING_PROXY_URL: Optional[str] = os.getenv("ROTATING_PROXY_URL")

    # LangSmith Tracing & Observability (Supports both LANGSMITH_* and LANGCHAIN_* aliases)
    LANGSMITH_TRACING: str = os.getenv("LANGSMITH_TRACING") or os.getenv("LANGCHAIN_TRACING_V2") or "true"
    LANGSMITH_API_KEY: Optional[str] = os.getenv("LANGSMITH_API_KEY") or os.getenv("LANGCHAIN_API_KEY")
    LANGSMITH_PROJECT: str = os.getenv("LANGSMITH_PROJECT") or os.getenv("LANGCHAIN_PROJECT") or "JobMateAI-Production"
    LANGSMITH_ENDPOINT: str = os.getenv("LANGSMITH_ENDPOINT") or os.getenv("LANGCHAIN_ENDPOINT") or "https://api.smith.langchain.com"

config = Config()

# Export both standard environment conventions for LangGraph & LangSmith SDKs
if config.LANGSMITH_API_KEY:
    # Official LangChain standard
    os.environ["LANGCHAIN_TRACING_V2"] = config.LANGSMITH_TRACING
    os.environ["LANGCHAIN_API_KEY"] = config.LANGSMITH_API_KEY
    os.environ["LANGCHAIN_PROJECT"] = config.LANGSMITH_PROJECT
    os.environ["LANGCHAIN_ENDPOINT"] = config.LANGSMITH_ENDPOINT
    
    # LangSmith direct naming
    os.environ["LANGSMITH_TRACING"] = config.LANGSMITH_TRACING
    os.environ["LANGSMITH_API_KEY"] = config.LANGSMITH_API_KEY
    os.environ["LANGSMITH_PROJECT"] = config.LANGSMITH_PROJECT
    os.environ["LANGSMITH_ENDPOINT"] = config.LANGSMITH_ENDPOINT
