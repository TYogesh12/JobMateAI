import os
import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path
from src.security.log_redactor import SecretRedactingFilter

LOGS_DIR = Path("logs")
LOGS_DIR.mkdir(parents=True, exist_ok=True)

# Formatter
LOG_FORMAT = "%(asctime)s [%(levelname)s] [%(name)s]: %(message)s"
DATE_FORMAT = "%Y-%m-%d %H:%M:%S"
formatter = logging.Formatter(LOG_FORMAT, datefmt=DATE_FORMAT)

# Redaction Filter
redactor = SecretRedactingFilter()

def create_rotating_handler(filename: str, max_bytes: int = 10 * 1024 * 1024, backup_count: int = 5) -> RotatingFileHandler:
    handler = RotatingFileHandler(LOGS_DIR / filename, maxBytes=max_bytes, backupCount=backup_count, encoding="utf-8")
    handler.setFormatter(formatter)
    handler.addFilter(redactor)
    return handler

def setup_logging():
    """Configures centralized categorized rotating loggers."""
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.INFO)
    
    # Clear existing handlers
    root_logger.handlers.clear()
    
    # Console Handler
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    console_handler.addFilter(redactor)
    root_logger.addHandler(console_handler)
    
    # General App Log
    app_handler = create_rotating_handler("app.log")
    root_logger.addHandler(app_handler)
    
    # Ingestion Logger
    ingestion_logger = logging.getLogger("ingestion")
    ingestion_logger.addHandler(create_rotating_handler("ingestion.log"))
    
    # Evaluation Logger
    eval_logger = logging.getLogger("evaluation")
    eval_logger.addHandler(create_rotating_handler("evaluation.log"))
    
    # Sync Logger (Notion & Supabase)
    sync_logger = logging.getLogger("sync")
    sync_logger.addHandler(create_rotating_handler("sync.log"))

# Automatically initialize on import
setup_logging()
