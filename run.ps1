# Run the JobMateAI Autonomous Multi-Agent System
# Environment variables are loaded automatically from .env via python-dotenv

# Activate virtual environment if available, then start server
if (Test-Path ".\.job\Scripts\python.exe") {
    .\.job\Scripts\python.exe -m uvicorn src.server.app:app --reload --port 8000
} else {
    python -m uvicorn src.server.app:app --reload --port 8000
}
