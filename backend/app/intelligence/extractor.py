"""Deterministic problem extraction, classification, entity detection, and signal analysis."""
import re
from dataclasses import dataclass, field

INDUSTRY_KEYWORDS: dict[str, tuple[str, ...]] = {
    "software-and-saas": ("saas", "subscription", "crm", "erp", "dashboard", "onboarding", "churn", "tenant"),
    "developer-tools": ("api", "sdk", "cli", "ci/cd", "docker", "kubernetes", "git", "typescript", "python", "debug", "build", "lint", "webhook"),
    "ai-and-automation": ("llm", "ai", "agent", "prompt", "embedding", "automation", "workflow", "zapier", "rag", "ollama", "model"),
    "marketing-and-advertising": ("seo", "ads", "campaign", "attribution", "analytics", "funnel", "conversion", "newsletter", "social media"),
    "e-commerce": ("shopify", "checkout", "cart", "inventory", "fulfillment", "storefront", "sku", "returns", "ecommerce"),
    "education": ("course", "student", "lms", "classroom", "grading", "curriculum", "tutoring", "learning"),
    "finance-and-business-operations": ("invoice", "accounting", "billing", "reconciliation", "tax", "payroll", "bookkeeping", "expense", "stripe"),
    "healthcare-administration": ("clinic", "patient", "hipaa", "ehr", "appointment", "scheduling", "medical billing", "intake"),
    "productivity": ("calendar", "notes", "task", "todo", "meeting", "time tracking", "focus", "notion", "kanban"),
    "cybersecurity": ("security", "vulnerability", "sso", "rbac", "audit log", "compliance", "soc2", "phishing", "secret", "firewall"),
    "creator-economy": ("podcast", "youtube", "creator", "sponsorship", "patreon", "video editing", "thumbnail", "audience"),
    "customer-experience": ("support", "ticket", "helpdesk", "zendesk", "intercom", "feedback", "nps", "live chat"),
    "human-resources": ("hiring", "recruiting", "applicant", "ats", "onboarding", "employee", "performance review", "hr"),
    "logistics": ("shipping", "freight", "warehouse", "supply chain", "tracking", "fleet", "delivery", "customs"),
    "communication": ("slack", "email", "inbox", "messaging", "async", "notification", "transcription", "call"),
    "general-business-problems": ("client", "agency", "proposal", "contract", "reporting", "spreadsheet", "manual"),
}

PROBLEM_INDICATORS = (
    "problem", "issue", "broken", "bug", "frustrat", "annoying", "slow", "missing",
    "wish", "need", "feature request", "doesn't support", "does not support", "cannot",
    "can't", "unable to", "hard to", "difficult to", "pain", "expensive", "alternative",
    "workaround", "manual", "tedious", "fails", "crash", "error", "limitation", "lack of",
)

FEATURE_REQUEST_INDICATORS = (
    "feature request", "would love", "please add", "wish there was", "support for",
    "ability to", "it would be great", "enhancement", "proposal", "missing feature",
)

WTP_INDICATORS = (
    "would pay", "willing to pay", "shut up and take my money", "paid plan", "enterprise",
    "budget", "pricing", "too expensive", "overpriced", "per seat", "roi", "worth paying",
)

WORKAROUND_PATTERNS = [
    re.compile(r"(?:currently|right now|for now|workaround)[^.!?]{5,180}[.!?]?", re.IGNORECASE),
    re.compile(r"(?:instead we|we have to|i have to|using spreadsheets|manually)[^.!?]{5,160}[.!?]?", re.IGNORECASE),
]

SEVERITY_HIGH = ("critical", "blocker", "production", "data loss", "unusable", "crash", "security", "broken", "hours every")
SEVERITY_MED = ("frustrating", "slow", "manual", "expensive", "annoying", "missing", "hard to", "tedious", "bug")

KNOWN_PRODUCTS = (
    "GitHub", "Jira", "Linear", "Notion", "Slack", "Zendesk", "Intercom", "Salesforce",
    "HubSpot", "Shopify", "Stripe", "QuickBooks", "Xero", "Zapier", "Make", "Airtable",
    "Google Sheets", "Excel", "Figma", "Vercel", "Docker", "Kubernetes", "Datadog",
    "Sentry", "PostgreSQL", "Redis", "Mailchimp", "Klaviyo", "Asana", "Trello", "ClickUp",
)

SEGMENT_MAP = {
    "developer-tools": "Software engineers and DevOps teams",
    "ai-and-automation": "AI builders and automation engineers",
    "marketing-and-advertising": "Growth marketers and marketing agencies",
    "e-commerce": "E-commerce merchants and store operators",
    "finance-and-business-operations": "Finance teams, accountants, and SMB founders",
    "customer-experience": "Customer support and success teams",
    "cybersecurity": "Security engineers and compliance leads",
    "human-resources": "Recruiters and people operations teams",
    "creator-economy": "Independent creators and media teams",
    "productivity": "Knowledge workers and small teams",
    "healthcare-administration": "Clinic administrators and operations managers",
    "education": "Educators and course creators",
    "logistics": "Operations and supply-chain coordinators",
    "communication": "Distributed teams and managers",
    "software-and-saas": "SaaS founders and product managers",
    "general-business-problems": "SMB owners, consultants, and agencies",
}


@dataclass
class ExtractedProblem:
    is_problem: bool
    title: str
    description: str
    industry_slug: str
    category_slug: str
    affected_segment: str
    main_frustration: str
    existing_workaround: str
    mentioned_alternatives: list[str] = field(default_factory=list)
    entities: list[tuple[str, str]] = field(default_factory=list)
    sentiment: str = "negative"
    severity_score: float = 50.0
    is_feature_request: bool = False
    has_wtp_signal: bool = False
    excerpt: str = ""


def classify_industry(text: str) -> str:
    lower = text.lower()
    best_slug = "general-business-problems"
    best_hits = 0
    for slug, keywords in INDUSTRY_KEYWORDS.items():
        hits = sum(1 for kw in keywords if kw in lower)
        if hits > best_hits:
            best_hits = hits
            best_slug = slug
    return best_slug


def classify_category(text: str, is_feature_request: bool) -> str:
    lower = text.lower()
    if any(k in lower for k in ("price", "pricing", "expensive", "overpriced", "per seat", "billing")):
        return "pricing-friction"
    if any(k in lower for k in ("integration", "sync", "webhook", "api", "import", "export")):
        return "integration-gap"
    if any(k in lower for k in ("manual", "tedious", "repetitive", "spreadsheet", "automate", "workflow")):
        return "workflow-inefficiency"
    if any(k in lower for k in ("slow", "latency", "crash", "reliability", "timeout", "bug", "broken")):
        return "reliability-performance"
    if is_feature_request:
        return "missing-feature"
    return "usability-friction"


def extract_problem_from_text(title: str, normalized_text: str) -> ExtractedProblem:
    lower = f"{title} {normalized_text}".lower()
    indicator_hits = sum(1 for ind in PROBLEM_INDICATORS if ind in lower)
    is_feature_request = any(ind in lower for ind in FEATURE_REQUEST_INDICATORS)
    has_wtp_signal = any(ind in lower for ind in WTP_INDICATORS)

    is_problem = indicator_hits >= 1 or is_feature_request or has_wtp_signal

    industry_slug = classify_industry(normalized_text)
    category_slug = classify_category(normalized_text, is_feature_request)

    mentioned = [prod for prod in KNOWN_PRODUCTS if re.search(rf"\b{re.escape(prod)}\b", normalized_text, re.IGNORECASE)]
    entities: list[tuple[str, str]] = [("product", p) for p in mentioned]

    workaround = ""
    for pat in WORKAROUND_PATTERNS:
        m = pat.search(normalized_text)
        if m:
            workaround = m.group(0).strip()
            break

    # Estimate severity deterministically
    high_hits = sum(1 for k in SEVERITY_HIGH if k in lower)
    med_hits = sum(1 for k in SEVERITY_MED if k in lower)
    severity = min(95.0, 35.0 + high_hits * 18.0 + med_hits * 9.0 + (8.0 if has_wtp_signal else 0.0))

    # Sentiment
    pos_hits = sum(1 for w in ("love", "great", "awesome", "helpful", "works well") if w in lower)
    neg_hits = sum(1 for w in ("hate", "broken", "frustrating", "terrible", "slow", "bug", "pain", "expensive", "fails") if w in lower)
    if neg_hits > pos_hits:
        sentiment = "negative"
    elif pos_hits > neg_hits and not is_feature_request:
        sentiment = "positive"
    else:
        sentiment = "mixed"

    clean_title = (title or normalized_text.split(".")[0]).strip()[:240]
    if not clean_title:
        clean_title = "Unclassified user problem"

    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", normalized_text) if s.strip()]
    frustration = sentences[0][:300] if sentences else clean_title
    excerpt = normalized_text[:450]

    return ExtractedProblem(
        is_problem=is_problem,
        title=clean_title,
        description=normalized_text[:1200],
        industry_slug=industry_slug,
        category_slug=category_slug,
        affected_segment=SEGMENT_MAP.get(industry_slug, "General users"),
        main_frustration=frustration,
        existing_workaround=workaround or "No explicit workaround stated in observed evidence.",
        mentioned_alternatives=mentioned,
        entities=entities,
        sentiment=sentiment,
        severity_score=round(severity, 1),
        is_feature_request=is_feature_request,
        has_wtp_signal=has_wtp_signal,
        excerpt=excerpt,
    )
