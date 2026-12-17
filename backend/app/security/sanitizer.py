"""Untrusted public content sanitization & prompt-injection defense."""
import html
import re

INJECTION_PATTERNS = [
    re.compile(r"ignore\s+(all\s+)?(previous|prior|above)\s+instructions", re.IGNORECASE),
    re.compile(r"system\s*prompt\s*:", re.IGNORECASE),
    re.compile(r"you\s+are\s+now\s+(a|an)\s+", re.IGNORECASE),
    re.compile(r"<\s*/?\s*(system|assistant|instruction)\s*>", re.IGNORECASE),
]

EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
PHONE_RE = re.compile(r"\b(?:\+?\d{1,3}[-.\s]?)?(?:\(?\d{3}\)?[-.\s]?)\d{3}[-.\s]?\d{4}\b")


def sanitize_untrusted_text(text: str, max_length: int = 8000, redact_pii: bool = True) -> str:
    """Strip HTML tags, normalize whitespace, optionally redact PII, and neutralize prompt-injection patterns."""
    if not text:
        return ""
    cleaned = html.unescape(text)
    cleaned = re.sub(r"<script[^>]*>.*?</script>", " ", cleaned, flags=re.IGNORECASE | re.DOTALL)
    cleaned = re.sub(r"<style[^>]*>.*?</style>", " ", cleaned, flags=re.IGNORECASE | re.DOTALL)
    cleaned = re.sub(r"<[^>]+>", " ", cleaned)
    cleaned = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", cleaned)
    if redact_pii:
        cleaned = EMAIL_RE.sub("[redacted-email]", cleaned)
        cleaned = PHONE_RE.sub("[redacted-phone]", cleaned)
    for pattern in INJECTION_PATTERNS:
        cleaned = pattern.sub("[filtered-untrusted-directive]", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned[:max_length]
