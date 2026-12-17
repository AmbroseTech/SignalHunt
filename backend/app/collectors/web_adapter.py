"""Responsible public website adapter enforcing SSRF protection, robots.txt, and rate limits."""
import time
from datetime import datetime, timezone
from typing import Any
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser

import httpx
from bs4 import BeautifulSoup

from app.collectors.base import BaseSourceAdapter, CollectedItem, CollectorResult
from app.core.config import get_settings
from app.security.ssrf import validate_public_url


class PublicWebsiteAdapter(BaseSourceAdapter):
    source_type = "website"

    def _is_allowed_by_robots(self, client: httpx.Client, url: str, user_agent: str) -> bool:
        parsed = urlparse(url)
        robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"
        rp = RobotFileParser()
        try:
            resp = client.get(robots_url)
            if resp.status_code == 200:
                rp.parse(resp.text.splitlines())
                return rp.can_fetch(user_agent, url)
        except Exception:
            return True
        return True

    def collect(self, config: dict[str, Any]) -> CollectorResult:
        settings = get_settings()
        urls: list[str] = config.get("urls", [])
        allowed_domains: list[str] = [d.lower() for d in config.get("allowed_domains", [])]
        rate_limit_s: float = float(config.get("rate_limit_seconds", settings.crawler_rate_limit_seconds))
        respect_robots: bool = bool(config.get("respect_robots", True))
        resolve_dns: bool = bool(config.get("resolve_dns", True))

        if not urls:
            return CollectorResult(items=[], error="No urls configured for PublicWebsiteAdapter")

        items: list[CollectedItem] = []
        errors: list[str] = []
        seen_canonical: set[str] = set()

        headers = {"User-Agent": settings.crawler_user_agent}
        with httpx.Client(timeout=settings.crawler_timeout_seconds, headers=headers, follow_redirects=False) as client:
            for idx, raw_url in enumerate(urls[:20]):
                if idx > 0 and rate_limit_s > 0:
                    time.sleep(min(rate_limit_s, 5.0))
                try:
                    safe_url = validate_public_url(raw_url, resolve_dns=resolve_dns)
                    host = (urlparse(safe_url).hostname or "").lower()
                    if allowed_domains and not any(host == d or host.endswith(f".{d}") for d in allowed_domains):
                        errors.append(f"Domain '{host}' not in allowed_domains")
                        continue
                    if respect_robots and not self._is_allowed_by_robots(client, safe_url, settings.crawler_user_agent):
                        errors.append(f"Blocked by robots.txt: {safe_url}")
                        continue

                    resp = client.get(safe_url)
                    if resp.is_redirect and resp.headers.get("location"):
                        next_url = urljoin(safe_url, resp.headers["location"])
                        next_url = validate_public_url(next_url, resolve_dns=resolve_dns)
                        resp = client.get(next_url)
                    resp.raise_for_status()

                    soup = BeautifulSoup(resp.text, "html.parser")
                    canonical_tag = soup.find("link", rel="canonical")
                    canonical = canonical_tag.get("href").strip() if canonical_tag and canonical_tag.get("href") else safe_url
                    if canonical in seen_canonical:
                        continue
                    seen_canonical.add(canonical)

                    for tag in soup(["script", "style", "noscript", "nav", "footer"]):
                        tag.decompose()
                    title = (soup.title.string.strip() if soup.title and soup.title.string else safe_url)[:400]
                    text = " ".join(soup.get_text(separator=" ").split())[:8000]

                    items.append(
                        CollectedItem(
                            external_id=f"web:{canonical[:200]}",
                            canonical_url=canonical,
                            title=title,
                            body=text,
                            published_at=datetime.now(timezone.utc),
                            metadata={"source_domain": host},
                        )
                    )
                except Exception as exc:
                    errors.append(f"{raw_url}: {exc}")

        return CollectorResult(items=items, error="; ".join(errors) if errors else None)
