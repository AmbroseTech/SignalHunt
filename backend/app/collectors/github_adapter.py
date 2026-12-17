"""GitHub public REST API adapter for issues, feature requests, and bug reports."""
from datetime import datetime, timezone
from typing import Any

import httpx

from app.collectors.base import BaseSourceAdapter, CollectedItem, CollectorResult
from app.core.config import get_settings


class GitHubAdapter(BaseSourceAdapter):
    source_type = "github"

    def collect(self, config: dict[str, Any]) -> CollectorResult:
        settings = get_settings()
        repos: list[str] = config.get("repositories", [])
        per_repo: int = min(int(config.get("per_repo_limit", 15)), 50)
        labels: str = config.get("labels", "")
        state: str = config.get("state", "open")

        if not repos:
            return CollectorResult(items=[], error="No repositories configured for GitHub adapter")

        headers = {
            "Accept": "application/vnd.github+json",
            "User-Agent": settings.crawler_user_agent,
            "X-GitHub-Api-Version": "2022-11-28",
        }
        token = config.get("token") or settings.github_token
        if token:
            headers["Authorization"] = f"Bearer {token}"

        items: list[CollectedItem] = []
        errors: list[str] = []

        with httpx.Client(timeout=settings.crawler_timeout_seconds, headers=headers) as client:
            for repo in repos:
                repo = repo.strip().strip("/")
                if "/" not in repo:
                    errors.append(f"Invalid repository format: {repo}")
                    continue
                params: dict[str, Any] = {"state": state, "per_page": per_repo, "sort": "updated", "direction": "desc"}
                if labels:
                    params["labels"] = labels
                try:
                    resp = client.get(f"https://api.github.com/repos/{repo}/issues", params=params)
                    if resp.status_code == 403 and "rate limit" in resp.text.lower():
                        errors.append(f"GitHub rate limit reached for {repo}")
                        break
                    resp.raise_for_status()
                    data = resp.json()
                    for issue in data:
                        if "pull_request" in issue:
                            continue
                        created_raw = issue.get("created_at")
                        published_at = (
                            datetime.fromisoformat(created_raw.replace("Z", "+00:00"))
                            if created_raw
                            else datetime.now(timezone.utc)
                        )
                        issue_labels = [lbl.get("name", "") for lbl in issue.get("labels", []) if isinstance(lbl, dict)]
                        items.append(
                            CollectedItem(
                                external_id=f"gh:{repo}#{issue.get('number')}",
                                canonical_url=issue.get("html_url", f"https://github.com/{repo}/issues/{issue.get('number')}"),
                                title=issue.get("title") or "",
                                body=issue.get("body") or "",
                                author_handle=(issue.get("user") or {}).get("login"),
                                published_at=published_at,
                                metadata={
                                    "repository": repo,
                                    "issue_number": issue.get("number"),
                                    "comments": issue.get("comments", 0),
                                    "labels": issue_labels,
                                    "reactions": (issue.get("reactions") or {}).get("total_count", 0),
                                },
                            )
                        )
                except Exception as exc:
                    errors.append(f"{repo}: {exc}")

        return CollectorResult(items=items, error="; ".join(errors) if errors else None)
