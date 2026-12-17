"""Unit tests for problem extraction, semantic clustering, transparent scoring, trends, and AI fallback."""
from datetime import datetime, timedelta, timezone

from app.intelligence.ai_provider import AnalysisContext, OllamaAIProvider
from app.intelligence.clustering import find_most_similar_problem
from app.intelligence.extractor import extract_problem_from_text
from app.intelligence.scorer import ScoreInput, calculate_opportunity_score
from app.intelligence.trends import compute_trend_metrics


def test_problem_extraction_signals():
    extracted = extract_problem_from_text(
        "Feature request: Stripe multi-currency invoice reconciliation for QuickBooks",
        "Our accounting team struggles with manual Stripe invoice reconciliation into QuickBooks. "
        "Currently we export CSVs into Excel every month. We would pay for an automated sync.",
    )
    assert extracted.is_problem is True
    assert extracted.industry_slug == "finance-and-business-operations"
    assert extracted.is_feature_request is True
    assert extracted.has_wtp_signal is True
    assert "Stripe" in extracted.mentioned_alternatives
    assert "QuickBooks" in extracted.mentioned_alternatives
    assert "Currently we export CSVs" in extracted.existing_workaround


def test_semantic_clustering_groups_similar_and_separates_unrelated():
    existing = [
        ("p1", "Flaky CI/CD tests slowing down GitHub Actions pipelines and Docker releases"),
        ("p2", "Shopify partial return inventory drift across third-party warehouses"),
    ]
    matched_id, sim = find_most_similar_problem(
        "Need automatic flaky test quarantine in GitHub Actions CI/CD pipelines",
        existing,
        threshold=0.25,
    )
    assert matched_id == "p1"
    assert sim >= 0.25

    unrelated_id, unrelated_sim = find_most_similar_problem(
        "Clinic patient intake scheduling requires HIPAA-compliant PDF forms",
        existing,
        threshold=0.35,
    )
    assert unrelated_id is None
    assert unrelated_sim < 0.35


def test_opportunity_scoring_insufficient_data_and_transparent_weights():
    insufficient = calculate_opportunity_score(
        ScoreInput(
            evidence_count=1,
            unique_source_count=1,
            growth_pct=None,
            severity_score=70,
            negative_ratio=1.0,
            wtp_evidence_count=1,
            mentioned_competitors_count=1,
            has_workarounds=True,
        )
    )
    assert insufficient.status == "insufficient_data"
    assert insufficient.total_score is None
    assert insufficient.insufficient_data_reason is not None

    scored = calculate_opportunity_score(
        ScoreInput(
            evidence_count=5,
            unique_source_count=2,
            growth_pct=60.0,
            severity_score=80.0,
            negative_ratio=0.8,
            wtp_evidence_count=3,
            mentioned_competitors_count=2,
            has_workarounds=True,
        )
    )
    assert scored.status == "scored"
    assert scored.total_score is not None
    assert 0 <= scored.total_score <= 100
    assert set(scored.dimensions.keys()) == {
        "frequency",
        "growth",
        "severity",
        "evidence_quality",
        "dissatisfaction",
        "commercial_intent",
        "whitespace",
    }


def test_trend_metrics_insufficient_history_and_rising():
    now = datetime.now(timezone.utc)
    one_point = compute_trend_metrics([now - timedelta(days=1)], window_label="30d", now=now)
    assert one_point.trend_status == "insufficient_history"
    assert one_point.has_sufficient_history is False

    rising = compute_trend_metrics(
        [now - timedelta(days=2), now - timedelta(days=5), now - timedelta(days=8), now - timedelta(days=40)],
        window_label="30d",
        now=now,
    )
    assert rising.has_sufficient_history is True
    assert rising.trend_status == "rising"
    assert rising.growth_pct == 200.0


def test_ollama_provider_falls_back_deterministically_when_unavailable():
    provider = OllamaAIProvider(base_url="http://127.0.0.1:19999", model="nonexistent", timeout_seconds=1)
    result = provider.analyze_opportunity(
        AnalysisContext(
            title="Flaky CI tests",
            description="CI tests fail randomly",
            industry="Developer tools",
            category="Reliability & Performance",
            affected_segment="Software engineers",
            main_frustration="Wasted build minutes",
            existing_workaround="Manual re-runs",
            mentioned_alternatives=["GitHub"],
            evidence_count=3,
            evidence_excerpts=["Flaky CI tests block merges"],
        )
    )
    assert result.generation_method == "deterministic"
    assert len(result.potential_products) >= 1
    assert len(result.validation_strategy) >= 1
