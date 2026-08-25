import logging
from notion_client import Client
from src.config import config

logger = logging.getLogger(__name__)
notion = Client(auth=config.NOTION_API_KEY)

def read_blocks_recursively(block_id: str, depth: int = 0) -> str:
    """
    Recursively fetches blocks using cursor pagination and formats them as Markdown.
    """
    if not block_id:
        return ""
        
    markdown_content = ""
    has_more = True
    next_cursor = None
    
    while has_more:
        try:
            response = notion.blocks.children.list(
                block_id=block_id,
                start_cursor=next_cursor,
                page_size=100
            )
        except Exception as e:
            logger.error(f"Failed to fetch Notion blocks for {block_id}: {e}")
            break
            
        for block in response.get("results", []):
            block_type = block.get("type")
            text_content = ""
            
            # Extract rich text content based on block type
            if block_type in ["paragraph", "heading_1", "heading_2", "heading_3", "bulleted_list_item", "numbered_list_item", "to_do", "callout", "quote"]:
                rich_text_arr = block.get(block_type, {}).get("rich_text", [])
                text_content = "".join([rt.get("plain_text", "") for rt in rich_text_arr])
                
            prefix = "  " * depth
            if block_type == "paragraph":
                markdown_content += f"{prefix}{text_content}\n\n"
            elif block_type == "heading_1":
                markdown_content += f"{prefix}# {text_content}\n\n"
            elif block_type == "heading_2":
                markdown_content += f"{prefix}## {text_content}\n\n"
            elif block_type == "heading_3":
                markdown_content += f"{prefix}### {text_content}\n\n"
            elif block_type == "bulleted_list_item":
                markdown_content += f"{prefix}- {text_content}\n"
            elif block_type == "numbered_list_item":
                markdown_content += f"{prefix}1. {text_content}\n"
            elif block_type == "callout" or block_type == "quote":
                markdown_content += f"{prefix}> {text_content}\n\n"
            
            # Fetch children recursively
            if block.get("has_children"):
                markdown_content += read_blocks_recursively(block.get("id"), depth + 1)
                
        has_more = response.get("has_more", False)
        next_cursor = response.get("next_cursor")
        
    return markdown_content

def fetch_candidate_profile() -> str:
    """Fetches the Candidate Profile Notion page as Markdown."""
    if not config.NOTION_PROFILE_PAGE_ID:
        logger.warning("NOTION_PROFILE_PAGE_ID not set, returning empty profile.")
        return ""
    return read_blocks_recursively(config.NOTION_PROFILE_PAGE_ID)

def fetch_search_preferences() -> str:
    """Fetches the Job Search Preferences Notion page as Markdown."""
    if not config.NOTION_PREFERENCES_PAGE_ID:
        logger.warning("NOTION_PREFERENCES_PAGE_ID not set, returning empty preferences.")
        return ""
    return read_blocks_recursively(config.NOTION_PREFERENCES_PAGE_ID)
