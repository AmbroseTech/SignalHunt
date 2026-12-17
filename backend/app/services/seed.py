"""Base reference data seeding and explicitly-labelled local sample dataset loader."""
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.collectors.base import CollectedItem
from app.intelligence.pipeline import ingest_collected_items
from app.models.billing import SubscriptionPlan
from app.models.problem import Category, Industry
from app.models.source import SourceRegistry
from app.models.user import Role

ROLES = [
    ("guest", "Unauthenticated public visitor"),
    ("free", "Free tier registered user"),
    ("pro", "Pro tier subscriber"),
    ("agency", "Agency tier subscriber"),
    ("admin", "Platform administrator"),
]

INDUSTRIES = [
    ("software-and-saas", "Software and SaaS"),
    ("developer-tools", "Developer tools"),
    ("ai-and-automation", "AI and automation"),
    ("marketing-and-advertising", "Marketing and advertising"),
    ("e-commerce", "E-commerce"),
    ("education", "Education"),
    ("finance-and-business-operations", "Finance and business operations"),
    ("healthcare-administration", "Healthcare administration"),
    ("productivity", "Productivity"),
    ("cybersecurity", "Cybersecurity"),
    ("creator-economy", "Creator economy"),
    ("customer-experience", "Customer experience"),
    ("human-resources", "Human resources"),
    ("logistics", "Logistics"),
    ("communication", "Communication"),
    ("general-business-problems", "General business problems"),
]

CATEGORIES = [
    ("missing-feature", "Missing Feature"),
    ("workflow-inefficiency", "Workflow Inefficiency"),
    ("pricing-friction", "Pricing Friction"),
    ("integration-gap", "Integration Gap"),
    ("reliability-performance", "Reliability & Performance"),
    ("usability-friction", "Usability Friction"),
]

PLANS = [
    {
        "slug": "free",
        "name": "Free",
        "price_monthly_cents": 0,
        "entitlements": {
            "max_watchlists": 1,
            "max_validation_projects": 2,
            "can_export_reports": False,
            "advanced_filters": False,
            "api_access": False,
            "team_seats": 1,
        },
    },
    {
        "slug": "pro",
        "name": "Pro",
        "price_monthly_cents": 1900,
        "entitlements": {
            "max_watchlists": 50,
            "max_validation_projects": 20,
            "can_export_reports": True,
            "advanced_filters": True,
            "api_access": False,
            "team_seats": 1,
        },
    },
    {
        "slug": "agency",
        "name": "Agency",
        "price_monthly_cents": 7900,
        "entitlements": {
            "max_watchlists": 250,
            "max_validation_projects": 100,
            "can_export_reports": True,
            "advanced_filters": True,
            "api_access": True,
            "team_seats": 5,
        },
    },
    {
        "slug": "business",
        "name": "Business",
        "price_monthly_cents": 14900,
        "entitlements": {
            "max_watchlists": 1000,
            "max_validation_projects": 500,
            "can_export_reports": True,
            "advanced_filters": True,
            "api_access": True,
            "team_seats": 20,
        },
    },
]

DEFAULT_SOURCES = [
    {
        "name": "GitHub Public Issues — Developer Tools",
        "description": "Collects open public feature requests and bug discussions from selected open-source repositories via the official GitHub REST API.",
        "source_type": "github",
        "config": {
            "repositories": ["fastapi/fastapi", "vercel/next.js"],
            "per_repo_limit": 10,
            "state": "open",
        },
        "collection_interval_minutes": 360,
        "rate_limit_per_minute": 20,
    },
    {
        "name": "Public RSS — Show & Ask Feeds",
        "description": "Collects public RSS/Atom feed discussions from configured community feeds.",
        "source_type": "rss",
        "config": {
            "feed_urls": ["https://hnrss.org/ask"],
            "limit_per_feed": 15,
        },
        "collection_interval_minutes": 360,
        "rate_limit_per_minute": 15,
    },
    {
        "name": "User-Submitted Public URLs",
        "description": "Responsible SSRF-protected extractor for public URLs submitted by users.",
        "source_type": "user_url",
        "config": {},
        "collection_interval_minutes": 1440,
        "rate_limit_per_minute": 10,
    },
]


def seed_base_data(db: Session) -> None:
    """Idempotently seed roles, industries, categories, subscription plans, and default source registry."""
    for name, desc in ROLES:
        if db.scalar(select(Role).where(Role.name == name)) is None:
            db.add(Role(name=name, description=desc))

    for slug, name in INDUSTRIES:
        if db.scalar(select(Industry).where(Industry.slug == slug)) is None:
            db.add(Industry(slug=slug, name=name))

    for slug, name in CATEGORIES:
        if db.scalar(select(Category).where(Category.slug == slug)) is None:
            db.add(Category(slug=slug, name=name))

    for plan_data in PLANS:
        if db.scalar(select(SubscriptionPlan).where(SubscriptionPlan.slug == plan_data["slug"])) is None:
            db.add(SubscriptionPlan(**plan_data))

    for src_data in DEFAULT_SOURCES:
        if db.scalar(select(SourceRegistry).where(SourceRegistry.name == src_data["name"])) is None:
            db.add(SourceRegistry(**src_data))

    db.commit()


def seed_sample_dataset(db: Session) -> dict:
    """Load explicitly labelled local demonstration records (is_sample_data=True).

    Every record runs through the exact same normalization, problem extraction,
    clustering, transparent scoring, and trend pipeline as live collected data.
    """
    seed_base_data(db)
    source = db.scalar(select(SourceRegistry).where(SourceRegistry.name == "GitHub Public Issues — Developer Tools"))
    if source is None:
        source = SourceRegistry(
            name="Sample Local Demonstration Source",
            description="Explicitly labelled sample dataset for local development demonstrations.",
            source_type="github",
            config={},
        )
        db.add(source)
        db.flush()

    now = datetime.now(timezone.utc)
    sample_items = [
        CollectedItem(
            external_id="sample:ci-flaky-1",
            canonical_url="https://github.com/example/ci-tooling/issues/101",
            title="Feature request: Automatic flaky test quarantine and root-cause diffing in CI/CD",
            body="Our engineering team wastes hours every week re-running broken GitHub Actions pipelines because of flaky integration tests. Currently we manually track flaky tests in a spreadsheet. We would pay for a lightweight CLI and webhook tool that quarantines flaky tests and correlates failures to commits.",
            author_handle="sample_dev_1",
            published_at=now - timedelta(days=2),
            metadata={"sample": True},
        ),
        CollectedItem(
            external_id="sample:ci-flaky-2",
            canonical_url="https://github.com/example/ci-tooling/issues/108",
            title="Flaky CI/CD test pipelines slowing down Docker releases",
            body="It is frustrating how slow and unreliable our GitHub CI/CD pipeline has become due to flaky tests. Right now we have to manually re-trigger jobs three times. Would love a paid plan tool that automatically detects flaky tests and summarizes root causes.",
            author_handle="sample_dev_2",
            published_at=now - timedelta(days=5),
            metadata={"sample": True},
        ),
        CollectedItem(
            external_id="sample:ci-flaky-3",
            canonical_url="https://github.com/example/ci-tooling/issues/92",
            title="Need better flaky test detection across GitHub Actions and Docker builds",
            body="Broken CI builds caused by intermittent test failures are a major blocker for our developer tools team. Instead we maintain a manual ignore list. Willing to pay for automated flaky test quarantine.",
            author_handle="sample_dev_3",
            published_at=now - timedelta(days=38),
            metadata={"sample": True},
        ),
        CollectedItem(
            external_id="sample:invoice-recon-1",
            canonical_url="https://github.com/example/finance-ops/issues/201",
            title="Stripe to QuickBooks multi-currency invoice reconciliation is manual and error-prone",
            body="Accounting teams struggle with multi-currency Stripe payout reconciliation into QuickBooks and Xero. Currently we export CSVs into Excel and manually match fees every month. Too expensive to hire extra bookkeeping help; we would pay for automated reconciliation.",
            author_handle="sample_fin_1",
            published_at=now - timedelta(days=3),
            metadata={"sample": True},
        ),
        CollectedItem(
            external_id="sample:invoice-recon-2",
            canonical_url="https://github.com/example/finance-ops/issues/209",
            title="Missing feature: Automated multi-currency Stripe payout reconciliation for QuickBooks",
            body="Reconciling Stripe multi-currency payouts with QuickBooks invoices is tedious and broken when refunds occur. Right now we have to fix journal entries manually in Google Sheets. Willing to pay for a reliable sync tool.",
            author_handle="sample_fin_2",
            published_at=now - timedelta(days=9),
            metadata={"sample": True},
        ),
        CollectedItem(
            external_id="sample:feedback-triage-1",
            canonical_url="https://github.com/example/cx-ops/issues/301",
            title="Zendesk and Intercom customer support tickets lack automated feature request clustering",
            body="Our customer support team receives hundreds of Zendesk and Intercom tickets each week, but product managers cannot see which missing features are requested most. Currently we tag tickets manually in Notion and Airtable. This workflow inefficiency costs hours every week.",
            author_handle="sample_pm_1",
            published_at=now - timedelta(days=1),
            metadata={"sample": True},
        ),
        CollectedItem(
            external_id="sample:feedback-triage-2",
            canonical_url="https://github.com/example/cx-ops/issues/312",
            title="Feature request: Cluster Zendesk and Intercom customer feedback into roadmap evidence",
            body="It is hard to connect Zendesk support tickets and Intercom chats to product decisions. Instead we copy quotes into a spreadsheet manually. Would pay for a tool that clusters customer complaints with links back to original tickets.",
            author_handle="sample_pm_2",
            published_at=now - timedelta(days=6),
            metadata={"sample": True},
        ),
        CollectedItem(
            external_id="sample:shopify-returns-1",
            canonical_url="https://github.com/example/ecom-ops/issues/401",
            title="Shopify return fraud and partial-refund inventory sync is broken across warehouses",
            body="E-commerce store operators using Shopify face painful inventory drift when partial returns arrive at third-party warehouses. Existing apps are overpriced per seat and still require manual SKU adjustments.",
            author_handle="sample_ecom_1",
            published_at=now - timedelta(days=4),
            metadata={"sample": True},
        ),
    ]

    stored, problems_hit = ingest_collected_items(db, source, sample_items, is_sample_data=True)
    return {"items_stored": stored, "problems_processed": problems_hit, "is_sample_data": True}
