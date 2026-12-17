"""End-to-end intelligence pipeline: RawDocument -> Problem -> Evidence -> Cluster -> Score -> Trend -> Analysis."""
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.collectors.base import CollectedItem
from app.core.config import get_settings
from app.intelligence.ai_provider import AnalysisContext, get_ai_provider
from app.intelligence.clustering import find_most_similar_problem
from app.intelligence.extractor import extract_problem_from_text
from app.intelligence.normalizer import compute_content_hash, detect_language, normalize_document, slugify
from app.intelligence.scorer import ScoreInput, calculate_opportunity_score
from app.intelligence.trends import compute_trend_metrics
from app.models.competitor import Competitor, CompetitorObservation
from app.models.opportunity import OpportunityAnalysis, OpportunityScore, TrendSnapshot
from app.models.problem import Category, Industry, Problem, ProblemCluster, ProblemEvidence
from app.models.source import ExtractedEntity, RawDocument, SourceRegistry


def _unique_problem_slug(db: Session, base_title: str) -> str:
    base = slugify(base_title, max_length=140)
    candidate = base
    suffix = 2
    while db.scalar(select(Problem.id).where(Problem.slug == candidate)) is not None:
        candidate = f"{base[:130]}-{suffix}"
        suffix += 1
    return candidate


def ingest_collected_items(
    db: Session,
    source: SourceRegistry,
    items: list[CollectedItem],
    is_sample_data: bool = False,
) -> tuple[int, int]:
    """Store deduplicated RawDocuments and run problem extraction + scoring.

    Returns (items_stored, problems_extracted_or_updated).
    """
    stored_count = 0
    problem_hits = 0

    for item in items:
        clean_title, normalized_text = normalize_document(item.title, item.body)
        if not normalized_text:
            continue
        content_hash = compute_content_hash(item.canonical_url, normalized_text)
        existing = db.scalar(select(RawDocument.id).where(RawDocument.content_hash == content_hash))
        if existing is not None:
            continue

        raw_doc = RawDocument(
            source_id=source.id,
            external_id=item.external_id[:255],
            canonical_url=item.canonical_url[:1024],
            content_hash=content_hash,
            title=clean_title[:500],
            body=item.body[:10000],
            normalized_text=normalized_text,
            author_handle=(item.author_handle or "")[:120] or None,
            language=detect_language(normalized_text),
            published_at=item.published_at or datetime.now(timezone.utc),
            is_sample_data=is_sample_data,
            processed=False,
            metadata_json=item.metadata or {},
        )
        db.add(raw_doc)
        db.flush()
        stored_count += 1

        problem = process_raw_document(db, raw_doc, source.name)
        if problem is not None:
            problem_hits += 1

    db.commit()
    return stored_count, problem_hits


def process_raw_document(db: Session, raw_doc: RawDocument, source_name: str) -> Optional[Problem]:
    """Extract problem record from a RawDocument, cluster semantically, and refresh score & trends."""
    extracted = extract_problem_from_text(raw_doc.title, raw_doc.normalized_text)
    raw_doc.processed = True

    for ent_type, ent_val in extracted.entities:
        db.add(
            ExtractedEntity(
                raw_document_id=raw_doc.id,
                entity_type=ent_type,
                entity_value=ent_val,
                confidence=80,
            )
        )

    if not extracted.is_problem:
        return None

    industry = db.scalar(select(Industry).where(Industry.slug == extracted.industry_slug))
    category = db.scalar(select(Category).where(Category.slug == extracted.category_slug))

    # Compare against existing problems in the same industry (or all if industry missing)
    stmt = select(Problem.id, Problem.title, Problem.description).where(Problem.deleted_at.is_(None))
    if industry:
        stmt = stmt.where(Problem.industry_id == industry.id)
    candidates = [(row[0], f"{row[1]} {row[2]}") for row in db.execute(stmt).all()]
    matched_id, similarity = find_most_similar_problem(
        f"{extracted.title} {extracted.description}",
        candidates,
        threshold=0.38,
    )

    observed_at = raw_doc.published_at or datetime.now(timezone.utc)

    if matched_id:
        problem = db.get(Problem, matched_id)
        assert problem is not None
        problem.frequency_count += 1
        if observed_at > problem.last_observed_at:
            problem.last_observed_at = observed_at
        if observed_at < problem.first_observed_at:
            problem.first_observed_at = observed_at
        merged_alts = sorted(set(problem.mentioned_alternatives or []) | set(extracted.mentioned_alternatives))
        problem.mentioned_alternatives = merged_alts
        if extracted.has_wtp_signal:
            problem.willingness_to_pay_signal = "observed"
        if problem.cluster_id:
            cluster = db.get(ProblemCluster, problem.cluster_id)
            if cluster:
                cluster.member_count += 1
    else:
        cluster = ProblemCluster(
            label=extracted.title[:200],
            summary=extracted.main_frustration[:400],
            member_count=1,
            similarity_threshold=0.38,
        )
        db.add(cluster)
        db.flush()

        problem = Problem(
            slug=_unique_problem_slug(db, extracted.title),
            title=extracted.title[:300],
            description=extracted.description,
            industry_id=industry.id if industry else None,
            category_id=category.id if category else None,
            cluster_id=cluster.id,
            affected_segment=extracted.affected_segment,
            main_frustration=extracted.main_frustration,
            existing_workaround=extracted.existing_workaround,
            mentioned_alternatives=extracted.mentioned_alternatives,
            sentiment=extracted.sentiment,
            severity_score=extracted.severity_score,
            frequency_count=1,
            evidence_quality=50.0,
            confidence_score=50.0,
            willingness_to_pay_signal="observed" if extracted.has_wtp_signal else "none_observed",
            competition_level=(
                "high"
                if len(extracted.mentioned_alternatives) >= 3
                else ("moderate" if len(extracted.mentioned_alternatives) >= 1 else "low_observed")
            ),
            ai_analysis_status="deterministic",
            is_sample_data=raw_doc.is_sample_data,
            first_observed_at=observed_at,
            last_observed_at=observed_at,
        )
        db.add(problem)
        db.flush()

    # Store supporting evidence record
    db.add(
        ProblemEvidence(
            problem_id=problem.id,
            raw_document_id=raw_doc.id,
            source_name=source_name,
            source_url=raw_doc.canonical_url,
            excerpt=extracted.excerpt,
            sentiment=extracted.sentiment,
            is_feature_request=extracted.is_feature_request,
            has_wtp_signal=extracted.has_wtp_signal,
            observed_at=observed_at,
        )
    )
    db.flush()

    # Record competitor observations for any mentioned existing products
    for alt_name in extracted.mentioned_alternatives:
        comp = db.scalar(select(Competitor).where(Competitor.name == alt_name))
        if comp is None:
            comp = Competitor(name=alt_name)
            db.add(comp)
            db.flush()
        exists_obs = db.scalar(
            select(CompetitorObservation.id).where(
                CompetitorObservation.competitor_id == comp.id,
                CompetitorObservation.problem_id == problem.id,
            )
        )
        if exists_obs is None:
            db.add(
                CompetitorObservation(
                    competitor_id=comp.id,
                    problem_id=problem.id,
                    complaint_summary=extracted.main_frustration[:400],
                    missing_capabilities=[extracted.title[:150]] if extracted.is_feature_request else [],
                    source_url=raw_doc.canonical_url,
                    added_manually=False,
                )
            )

    refresh_problem_intelligence(db, problem)
    return problem


def refresh_problem_intelligence(
    db: Session,
    problem: Problem,
    run_analysis: bool = True,
    custom_weights: Optional[dict[str, float]] = None,
) -> tuple[OpportunityScore, Optional[OpportunityAnalysis]]:
    """Recalculate trend snapshots, transparent opportunity score, and opportunity analysis."""
    settings = get_settings()
    evidence_rows = db.scalars(select(ProblemEvidence).where(ProblemEvidence.problem_id == problem.id)).all()
    observed_dates = [ev.observed_at for ev in evidence_rows]

    # Compute 30d trend snapshot
    trend_30d = compute_trend_metrics(observed_dates, window_label="30d")
    problem.growth_rate = trend_30d.growth_pct or 0.0
    db.add(
        TrendSnapshot(
            problem_id=problem.id,
            window_label="30d",
            snapshot_at=datetime.now(timezone.utc),
            mention_count=trend_30d.mention_count,
            previous_mention_count=trend_30d.previous_mention_count,
            growth_pct=trend_30d.growth_pct,
            trend_status=trend_30d.trend_status,
            has_sufficient_history=trend_30d.has_sufficient_history,
        )
    )

    unique_sources = len({ev.source_name for ev in evidence_rows})
    neg_count = sum(1 for ev in evidence_rows if ev.sentiment in ("negative", "mixed"))
    wtp_count = sum(1 for ev in evidence_rows if ev.has_wtp_signal)
    has_workarounds = bool(
        problem.existing_workaround and "No explicit workaround" not in problem.existing_workaround
    )

    score_out = calculate_opportunity_score(
        ScoreInput(
            evidence_count=len(evidence_rows),
            unique_source_count=unique_sources,
            growth_pct=trend_30d.growth_pct,
            severity_score=problem.severity_score,
            negative_ratio=neg_count / max(1, len(evidence_rows)),
            wtp_evidence_count=wtp_count,
            mentioned_competitors_count=len(problem.mentioned_alternatives or []),
            has_workarounds=has_workarounds,
        ),
        weights=custom_weights or settings.scoring_weights,
    )

    existing_score = db.scalar(select(OpportunityScore).where(OpportunityScore.problem_id == problem.id))
    if existing_score is None:
        existing_score = OpportunityScore(problem_id=problem.id)
        db.add(existing_score)
    existing_score.status = score_out.status
    existing_score.total_score = score_out.total_score
    existing_score.dimensions = score_out.dimensions
    existing_score.weights = score_out.weights
    existing_score.explanation = score_out.explanation
    existing_score.insufficient_data_reason = score_out.insufficient_data_reason

    problem.evidence_quality = (
        score_out.dimensions.get("evidence_quality", {}).get("score", 40.0) if score_out.dimensions else 30.0
    )
    problem.confidence_score = min(95.0, 30.0 + len(evidence_rows) * 10.0 + unique_sources * 10.0)

    analysis_row = db.scalar(select(OpportunityAnalysis).where(OpportunityAnalysis.problem_id == problem.id))
    if run_analysis or analysis_row is None:
        provider = get_ai_provider()
        generated = provider.analyze_opportunity(
            AnalysisContext(
                title=problem.title,
                description=problem.description,
                industry=problem.industry.name if problem.industry else "General Business",
                category=problem.category.name if problem.category else "General",
                affected_segment=problem.affected_segment,
                main_frustration=problem.main_frustration,
                existing_workaround=problem.existing_workaround,
                mentioned_alternatives=problem.mentioned_alternatives or [],
                evidence_count=len(evidence_rows),
                evidence_excerpts=[ev.excerpt for ev in evidence_rows[:5]],
            )
        )
        if analysis_row is None:
            analysis_row = OpportunityAnalysis(problem_id=problem.id)
            db.add(analysis_row)
        analysis_row.executive_summary = generated.executive_summary
        analysis_row.why_it_matters = generated.why_it_matters
        analysis_row.who_experiences_it = generated.who_experiences_it
        analysis_row.inadequacy_of_existing = generated.inadequacy_of_existing
        analysis_row.current_workarounds = generated.current_workarounds
        analysis_row.potential_products = generated.potential_products
        analysis_row.smallest_viable_solution = generated.smallest_viable_solution
        analysis_row.differentiation = generated.differentiation
        analysis_row.monetization_hypotheses = generated.monetization_hypotheses
        analysis_row.validation_strategy = generated.validation_strategy
        analysis_row.risks = generated.risks
        analysis_row.generation_method = generated.generation_method
        analysis_row.model_name = generated.model_name
        problem.ai_analysis_status = generated.generation_method

    db.flush()
    return existing_score, analysis_row
