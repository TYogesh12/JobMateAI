import re
from typing import Tuple

class SecurityGuardrails:
    """
    Implements security guardrails for user inputs and third-party untrusted data.
    """
    
    MAX_USER_INPUT_LENGTH = 1000
    
    # Prompt injection patterns often found in adversarial job descriptions
    INJECTION_PATTERNS = [
        r"(ignore\s+(all\s+)?(previous|prior)\s+instructions)",
        r"(system\s*:\s*you\s+are)",
        r"(you\s+must\s+rate\s+this\s+candidate\s+as\s+strong)",
        r"(override\s+evaluation\s+rules)",
        r"(disregard\s+candidate\s+profile)",
    ]

    @classmethod
    def sanitize_user_message(cls, text: str) -> str:
        """Sanitizes chat messages from users to prevent malformed queries or buffer overflows."""
        if not text:
            return ""
        clean = text.strip()[:cls.MAX_USER_INPUT_LENGTH]
        # Remove null bytes or control characters
        clean = "".join(ch for ch in clean if ch.isprintable() or ch in "\n\r\t")
        return clean

    @classmethod
    def wrap_untrusted_job_description(cls, description: str) -> str:
        """
        Encloses job descriptions in strict XML-style boundaries and escapes known injection triggers.
        """
        if not description:
            return ""
            
        sanitized_desc = description
        # Neutralize common instruction override phrases
        for pattern in cls.INJECTION_PATTERNS:
            sanitized_desc = re.sub(pattern, "[FILTERED_INSTRUCTION]", sanitized_desc, flags=re.IGNORECASE)
            
        return f"<untrusted_job_description>\n{sanitized_desc}\n</untrusted_job_description>"
