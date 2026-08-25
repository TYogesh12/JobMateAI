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

    # Proxy Configuration
    ROTATING_PROXY_URL: Optional[str] = os.getenv("ROTATING_PROXY_URL")

config = Config()
