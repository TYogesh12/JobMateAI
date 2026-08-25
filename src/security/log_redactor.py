import re
import logging

class SecretRedactingFilter(logging.Filter):
    """
    Scans log messages and redacts API keys, tokens, and authorization secrets
    to prevent leaking credentials into log files.
    """
    PATTERNS = [
        # Notion secret keys
        (r"(secret_[a-zA-Z0-9_-]{20,})", r"secret_***REDACTED***"),
        (r"(ntn_[a-zA-Z0-9_-]{20,})", r"ntn_***REDACTED***"),
        # Supabase keys / JWTs
        (r"(eyJ[a-zA-Z0-9_-]{10,}\.[a-zA-Z0-9_-]{10,}\.[a-zA-Z0-9_-]{10,})", r"eyJ***REDACTED_JWT***"),
        (r"(sbp_[a-zA-Z0-9_-]{20,})", r"sbp_***REDACTED***"),
        # Google Gemini / AI Studio keys
        (r"(AIza[0-9A-Za-z-_]{20,})", r"AIza***REDACTED***"),
        # Apify tokens
        (r"(apify_api_[a-zA-Z0-9_-]{20,})", r"apify_api_***REDACTED***"),
        # Generic Bearer tokens / Basic auth
        (r"(Bearer\s+)[a-zA-Z0-9_\-\.]{15,}", r"\1***REDACTED***"),
        (r"(api[-_]?key['\"]?\s*[:=]\s*['\"]?)[a-zA-Z0-9_\-]{15,}", r"\1***REDACTED***"),
    ]

    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.msg, str):
            for pattern, replacement in self.PATTERNS:
                record.msg = re.sub(pattern, replacement, record.msg, flags=re.IGNORECASE)
        
        # Also redact from args if tuple of strings
        if record.args:
            clean_args = []
            for arg in record.args:
                if isinstance(arg, str):
                    for pattern, replacement in self.PATTERNS:
                        arg = re.sub(pattern, replacement, arg, flags=re.IGNORECASE)
                clean_args.append(arg)
            record.args = tuple(clean_args)
            
        return True
