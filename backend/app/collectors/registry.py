"""Central adapter registry for SignalHunt."""
from app.collectors.base import BaseSourceAdapter
from app.collectors.github_adapter import GitHubAdapter
from app.collectors.rss_adapter import RSSAdapter
from app.collectors.user_url_adapter import UserURLAdapter
from app.collectors.web_adapter import PublicWebsiteAdapter

ADAPTERS: dict[str, type[BaseSourceAdapter]] = {
    "github": GitHubAdapter,
    "rss": RSSAdapter,
    "website": PublicWebsiteAdapter,
    "user_url": UserURLAdapter,
}


def get_adapter(source_type: str) -> BaseSourceAdapter:
    adapter_cls = ADAPTERS.get(source_type)
    if adapter_cls is None:
        raise ValueError(f"Unsupported source_type: {source_type}")
    return adapter_cls()
