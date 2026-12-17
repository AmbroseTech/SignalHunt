"""User-submitted public URL collector with SSRF protection."""
from typing import Any

from app.collectors.base import BaseSourceAdapter, CollectorResult
from app.collectors.web_adapter import PublicWebsiteAdapter


class UserURLAdapter(BaseSourceAdapter):
    source_type = "user_url"

    def collect(self, config: dict[str, Any]) -> CollectorResult:
        url = config.get("url")
        if not url:
            return CollectorResult(items=[], error="Missing url")
        web = PublicWebsiteAdapter()
        return web.collect(
            {
                "urls": [url],
                "rate_limit_seconds": 0,
                "respect_robots": bool(config.get("respect_robots", True)),
                "resolve_dns": bool(config.get("resolve_dns", True)),
            }
        )
