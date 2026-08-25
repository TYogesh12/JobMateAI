import logging
import datetime
from notion_client import Client
from src.config import config

logger = logging.getLogger(__name__)
notion = Client(auth=config.NOTION_API_KEY)

class PipelineMetrics:
    def __init__(self):
        self.sources_searched = []
        self.jobs_retrieved = 0
        self.rejected_by_validation = 0
        self.dropped_as_duplicates = 0
        self.rejected_by_rule_engine = 0
        self.jobs_inserted = 0
        self.strong_matches = 0
        self.medium_matches = 0
        self.low_matches = 0
        self.notion_sync_failures = 0
        
    def generate_report(self) -> str:
        report = f"""
        === Job Discovery Pipeline Execution Report ===
        Date: {datetime.datetime.now().isoformat()}
        Sources Searched: {', '.join(self.sources_searched)}
        Jobs Retrieved (Raw): {self.jobs_retrieved}
        Rejected by Validation: {self.rejected_by_validation}
        Dropped as Duplicates (DB & In-flight): {self.dropped_as_duplicates}
        Rejected by Rule Engine: {self.rejected_by_rule_engine}
        Novel Jobs Evaluated & Inserted: {self.jobs_inserted}
        
        Evaluation Breakdown:
        - Strong: {self.strong_matches}
        - Medium: {self.medium_matches}
        - Low: {self.low_matches}
        
        Notion Sync Failures: {self.notion_sync_failures}
        ================================================
        """
        return report

    def update_notion_metrics(self):
        """Updates the Notion Summary Metrics page/database with the latest counts."""
        if not config.NOTION_METRICS_PAGE_ID:
            logger.warning("NOTION_METRICS_PAGE_ID not set. Skipping metrics sync.")
            return
            
        try:
            # Depending on if METRICS is a page with blocks or a database, implementation varies.
            # Assuming a Page with blocks that need updating, or appending a new row to a DB.
            # We'll append a summary row for this run as a simple robust approach.
            notion.blocks.children.append(
                block_id=config.NOTION_METRICS_PAGE_ID,
                children=[
                    {
                        "object": "block",
                        "type": "paragraph",
                        "paragraph": {
                            "rich_text": [
                                {
                                    "type": "text",
                                    "text": {
                                        "content": f"Run {datetime.datetime.now().strftime('%Y-%m-%d %H:%M')}: {self.jobs_inserted} new jobs ({self.strong_matches} Strong). {self.dropped_as_duplicates} duplicates dropped."
                                    }
                                }
                            ]
                        }
                    }
                ]
            )
        except Exception as e:
            logger.error(f"Failed to update Notion Summary Metrics: {e}")
