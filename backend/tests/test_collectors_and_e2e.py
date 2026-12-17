"""Source adapter tests (mocked HTTP) and full end-to-end API workflow tests."""
from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.collectors.github_adapter import GitHubAdapter
from app.collectors.rss_adapter import RSSAdapter
from app.models.source import SourceRegistry
from app.workers.tasks import execute_source_run


def test_github_adapter_with_mocked_api():
    fake_issues = [
        {
            "number": 42,
            "title": "Feature request: Native webhook retry dashboard",
            "body": "We struggle to debug failed webhooks and would pay for a built-in replay UI.",
            "html_url": "https://github.com/acme/sdk/issues/42",
            "created_at": "2026-12-01T10:00:00Z",
            "user": {"login": "octodev"},
            "comments": 5,
            "labels": [{"name": "enhancement"}],
            "reactions": {"total_count": 12},
        },
        {
            "number": 43,
            "title": "PR that should be skipped",
            "pull_request": {"url": "https://api.github.com/repos/acme/sdk/pulls/43"},
        },
    ]
    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = fake_issues
    mock_resp.raise_for_status.return_value = None

    with patch("app.collectors.github_adapter.httpx.Client") as mock_client_cls:
        mock_client_cls.return_value.__enter__.return_value.get.return_value = mock_resp
        result = GitHubAdapter().collect({"repositories": ["acme/sdk"], "per_repo_limit": 10})

    assert result.error is None
    assert len(result.items) == 1
    assert result.items[0].external_id == "gh:acme/sdk#42"


def test_rss_adapter_with_mocked_feed():
    rss_xml = """<?xml version="1.0" encoding="UTF-8"?>
    <rss version="2.0"><channel><title>Ask Feed</title>
      <item>
        <title>Why is invoice reconciliation still so manual?</title>
        <link>https://example.com/post/1</link>
        <guid>post-1</guid>
        <description>Currently we manually reconcile Stripe and QuickBooks in Excel.</description>
      </item>
    </channel></rss>"""

    mock_resp = MagicMock()
    mock_resp.is_redirect = False
    mock_resp.text = rss_xml
    mock_resp.raise_for_status.return_value = None

    with patch("app.collectors.rss_adapter.httpx.Client") as mock_client_cls:
        mock_client_cls.return_value.__enter__.return_value.get.return_value = mock_resp
        result = RSSAdapter().collect({"feed_urls": ["https://example.com/rss.xml"], "resolve_dns": False})

    assert result.error is None
    assert len(result.items) == 1
    assert "invoice reconciliation" in result.items[0].title.lower()


def test_fault_isolated_source_run(db_session: Session):
    bad_source = SourceRegistry(
        name="Broken Source",
        description="Intentionally invalid config",
        source_type="github",
        config={"repositories": []},
    )
    db_session.add(bad_source)
    db_session.commit()

    run = execute_source_run(db_session, bad_source)
    assert run.status == "failed"
    assert bad_source.status == "degraded"
    assert run.error_message is not None


def test_full_end_to_end_user_journey(client: TestClient, admin_headers: dict[str, str]):
    # 1. Admin seeds explicitly labelled local sample dataset
    seed_resp = client.post("/api/v1/admin/seed-sample", headers=admin_headers)
    assert seed_resp.status_code == 200
    assert seed_resp.json()["items_stored"] >= 5

    # 2. Register normal user
    reg = client.post(
        "/api/v1/auth/register",
        json={"email": "builder@example.com", "password": "BuilderPass123!", "full_name": "Alex Builder"},
    )
    assert reg.status_code == 201
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    # 3. Discover problems with filters
    disc = client.get("/api/v1/discover?q=Stripe&wtp=observed")
    assert disc.status_code == 200
    items = disc.json()["items"]
    assert len(items) >= 1
    problem_id = items[0]["id"]

    # 4. Inspect opportunity details + evidence
    opp = client.get(f"/api/v1/opportunities/{problem_id}")
    assert opp.status_code == 200
    opp_data = opp.json()
    assert len(opp_data["evidence"]) >= 1
    assert opp_data["analysis"] is not None

    # 5. Export Markdown, PDF, and Shareable SVG Card
    md_resp = client.get(f"/api/v1/opportunities/{problem_id}/report?format=markdown")
    assert md_resp.status_code == 200
    assert "# Opportunity Report:" in md_resp.text

    pdf_resp = client.get(f"/api/v1/opportunities/{problem_id}/report?format=pdf")
    assert pdf_resp.status_code == 200
    assert pdf_resp.content.startswith(b"%PDF")

    svg_resp = client.get(f"/api/v1/opportunities/{problem_id}/card.svg")
    assert svg_resp.status_code == 200
    assert "<svg" in svg_resp.text

    # 6. Save opportunity & create watchlist
    save = client.post("/api/v1/saved-opportunities", json={"problem_id": problem_id}, headers=headers)
    assert save.status_code == 201

    wl = client.post(
        "/api/v1/watchlists",
        json={"name": "Fintech Ops", "followed_keywords": ["stripe", "reconciliation"]},
        headers=headers,
    )
    assert wl.status_code == 201
    wl_id = wl.json()["id"]

    # Free plan limits to 1 watchlist -> 2nd should return 403
    wl2 = client.post("/api/v1/watchlists", json={"name": "Second WL"}, headers=headers)
    assert wl2.status_code == 403

    # Upgrade via local dev billing -> 2nd watchlist now succeeds
    up = client.post("/api/v1/billing/change-plan", json={"plan_slug": "pro"}, headers=headers)
    assert up.status_code == 200
    assert client.post("/api/v1/watchlists", json={"name": "Second WL"}, headers=headers).status_code == 201

    # Add problem to watchlist
    add_item = client.post(
        f"/api/v1/watchlists/{wl_id}/items",
        json={"problem_id": problem_id, "notes": "High priority"},
        headers=headers,
    )
    assert add_item.status_code == 201

    # 7. Create Validation Project & record real interview
    vp = client.post("/api/v1/validation/projects", json={"problem_id": problem_id}, headers=headers)
    assert vp.status_code == 201
    vp_id = vp.json()["id"]

    iv = client.post(
        f"/api/v1/validation/projects/{vp_id}/interviews",
        json={"interviewee_role": "Controller at SMB", "outcome": "positive", "willing_to_pay": "$49/mo"},
        headers=headers,
    )
    assert iv.status_code == 201
    assert iv.json()["observed_outcomes"]["positive_interviews"] == 1

    # 8. Publish Public Report & open WITHOUT authentication
    rep = client.post("/api/v1/reports", json={"problem_id": problem_id, "is_public": True}, headers=headers)
    assert rep.status_code == 201
    slug = rep.json()["slug"]

    pub = client.get(f"/api/v1/reports/public/{slug}")
    assert pub.status_code == 200
    assert pub.json()["cta"] == "Discover your next opportunity with SignalHunt."

    widget = client.get(f"/api/v1/reports/public/{slug}/widget")
    assert widget.status_code == 200
    assert "SignalHunt" in widget.text

    # 9. Dashboard, Customer Voice, Trends, Competitors
    dash = client.get("/api/v1/analytics/dashboard", headers=headers)
    assert dash.status_code == 200
    assert dash.json()["total_problems"] >= 1
    assert dash.json()["saved_opportunities_count"] == 1

    voice = client.get("/api/v1/analytics/customer-voice")
    assert voice.status_code == 200
    assert voice.json()["total_evidence_records"] >= 1

    trends = client.get("/api/v1/trends?window=30d")
    assert trends.status_code == 200
    assert len(trends.json()["items"]) >= 1

    comps = client.get("/api/v1/competitors")
    assert comps.status_code == 200
    assert comps.json()["total"] >= 1
