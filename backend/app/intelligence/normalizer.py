"""Content normalization, language detection, deduplication hashing, and slug generation."""
import hashlib
import re

from app.security.sanitizer import sanitize_untrusted_text


def normalize_document(title: str, body: str) -> tuple[str, str]:
    clean_title = sanitize_untrusted_text(title, max_length=500)
    clean_body = sanitize_untrusted_text(body, max_length=8000)
    combined = f"{clean_title}\n\n{clean_body}".strip() if clean_title else clean_body
    return clean_title, combined


def compute_content_hash(canonical_url: str, normalized_text: str) -> str:
    payload = f"{canonical_url.strip().lower()}|{normalized_text[:2000].lower()}"
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def detect_language(text: str) -> str:
    sample = text.lower()
    spanish_hits = sum(1 for w in (" problema ", " necesito ", " porque ", " herramienta ", " precios ") if w in sample)
    french_hits = sum(1 for w in (" problème ", " besoin ", " pourquoi ", " outil ", " prix ") if w in sample)
    german_hits = sum(1 for w in (" problem ", " brauche ", " warum ", " werkzeug ", " preise ") if w in sample)
    if spanish_hits >= 2:
        return "es"
    if french_hits >= 2:
        return "fr"
    if german_hits >= 2:
        return "de"
    return "en"


def slugify(text: str, max_length: int = 120) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    slug = re.sub(r"-{2,}", "-", slug)
    return slug[:max_length] or "problem"
