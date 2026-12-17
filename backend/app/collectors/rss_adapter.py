"""RSS and Atom public feed adapter with SSRF validation."""
from calendar import timegm
from datetime import datetime, timezone
from typing import Any

import feedparser
import httpx

from app.collectors.base import BaseSourceAdapter, CollectedItem, CollectorResult
from app.core.config import get_settings
from app.security.ssrf import validate_public_url


class RSSAdapter(BaseSourceAdapter):
    source_type = "rss"

    def collect(self, config: dict[str, Any]) -> CollectorResult:
        settings = get_settings()
        feed_urls: list[str] = config.get("feed_urls", [])
        limit: int = min(int(config.get("limit_per_feed", 20)), 50)
        resolve_dns: bool = bool(config.get("resolve_dns", True))

        if not feed_urls:
            return CollectorResult(items=[], error="No feed_urls configured for RSS adapter")

        items: list[CollectedItem] = []
        errors: list[str] = []

        headers = {"User-Agent": settings.crawler_user_agent}
        with httpx.Client(timeout=settings.crawler_timeout_seconds, headers=headers, follow_redirects=False) as client:
            for url in feed_urls:
                try:
                    safe_url = validate_public_url(url, resolve_dns=resolve_dns)
                    resp = client.get(safe_url)
                    if resp.is_redirect and resp.headers.get("location"):
                        redirect_url = validate_public_url(resp.headers["location"], resolve_dns=resolve_dns)
                        resp = client.get(redirect_url)
                    resp.raise_for_status()
                    parsed = feedparser.parse(resp.text)
                    for entry in parsed.entries[:limit]:
                        link = entry.get("link") or safe_url
                        entry_id = entry.get("id") or link
                        published_parsed = entry.get("published_parsed") or entry.get("updated_parsed")
                        if published_parsed:
                            published_at = datetime.fromtimestamp(timegm(published_parsed), tz=timezone.utc)
                        else:
                            published_at = datetime.now(timezone.utc)
                        summary = entry.get("summary") or entry.get("description") or ""
                        items.append(
                            CollectedItem(
                                external_id=f"rss:{entry_id[:200]}",
                                canonical_url=link,
                                title=entry.get("title") or "",
                                body=summary,
                                author_handle=entry.get("author"),
                                published_at=published_at,
                                metadata={"feed_url": safe_url, "feed_title": parsed.feed.get("title", "")},
                            )
                        )
                except Exception as exc:
                    errors.append(f"{url}: {exc}")

        return CollectorResult(items=items, error="; ".join(errors) if errors else None)
