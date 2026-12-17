"""Transparent 7-dimension weighted Opportunity Scoring engine.

Never fabricates scores when evidence is insufficient; clearly explains every dimension.
"""
from dataclasses import dataclass
from typing import Optional


@dataclass
class ScoreInput:
    evidence_count: int
    unique_source_count: int
    growth_pct: Optional[float]
    severity_score: float
    negative_ratio: float
    wtp_evidence_count: int
    mentioned_competitors_count: int
    has_workarounds: bool


@dataclass
class ScoreOutput:
    status: str  # "scored" | "insufficient_data"
    total_score: Optional[float]
    dimensions: dict[str, dict]
    weights: dict[str, float]
    explanation: str
    insufficient_data_reason: Optional[str] = None


DEFAULT_WEIGHTS: dict[str, float] = {
    "frequency": 0.20,
    "growth": 0.15,
    "severity": 0.15,
    "evidence_quality": 0.15,
    "dissatisfaction": 0.15,
    "commercial_intent": 0.10,
    "whitespace": 0.10,
}


def calculate_opportunity_score(
    inp: ScoreInput,
    weights: Optional[dict[str, float]] = None,
    min_evidence_for_score: int = 2,
) -> ScoreOutput:
    active_weights = dict(DEFAULT_WEIGHTS)
    if weights:
        active_weights.update(weights)
    weight_sum = sum(active_weights.values())
    if weight_sum <= 0:
        active_weights = dict(DEFAULT_WEIGHTS)
        weight_sum = 1.0
    # Normalize weights to sum to 1.0
    norm_weights = {k: round(v / weight_sum, 4) for k, v in active_weights.items()}

    if inp.evidence_count < min_evidence_for_score:
        return ScoreOutput(
            status="insufficient_data",
            total_score=None,
            dimensions={},
            weights=norm_weights,
            explanation=(
                f"Insufficient evidence ({inp.evidence_count} record(s); minimum {min_evidence_for_score} required). "
                "SignalHunt does not manufacture opportunity scores from a single isolated observation."
            ),
            insufficient_data_reason=(
                f"Only {inp.evidence_count} supporting discussion(s) observed; at least {min_evidence_for_score} needed."
            ),
        )

    # 1. Problem frequency (bounded logarithmic-style scale, NOT equated to market size)
    freq_score = min(100.0, 25.0 + inp.evidence_count * 12.5)

    # 2. Growth in discussion volume
    if inp.growth_pct is None:
        growth_score = 40.0
        growth_note = "Baseline (insufficient multi-period history; neutral 40/100)"
    else:
        growth_score = max(0.0, min(100.0, 50.0 + inp.growth_pct * 0.5))
        growth_note = f"{inp.growth_pct:+.1f}% observed volume change vs prior window"

    # 3. Severity
    severity_score = max(0.0, min(100.0, inp.severity_score))

    # 4. Evidence quality (unique sources + workarounds + volume)
    quality_score = min(
        100.0,
        30.0 + inp.unique_source_count * 20.0 + (15.0 if inp.has_workarounds else 0.0) + min(25.0, inp.evidence_count * 5.0),
    )

    # 5. Existing solution dissatisfaction
    dissatisfaction_score = max(10.0, min(100.0, inp.negative_ratio * 100.0))

    # 6. Commercial intent signals (willingness-to-pay mentions)
    wtp_ratio = inp.wtp_evidence_count / max(1, inp.evidence_count)
    commercial_score = min(100.0, 20.0 + wtp_ratio * 80.0)

    # 7. Competitive whitespace (fewer entrenched mentioned competitors -> higher whitespace, bounded)
    if inp.mentioned_competitors_count == 0:
        whitespace_score = 70.0
        whitespace_note = "No dominant existing product named in evidence (unverified whitespace)"
    elif inp.mentioned_competitors_count <= 2:
        whitespace_score = 65.0
        whitespace_note = f"{inp.mentioned_competitors_count} existing product(s) mentioned with friction"
    else:
        whitespace_score = max(25.0, 65.0 - (inp.mentioned_competitors_count - 2) * 10.0)
        whitespace_note = f"{inp.mentioned_competitors_count} existing products mentioned (crowded segment)"

    dimensions = {
        "frequency": {
            "score": round(freq_score, 1),
            "weight": norm_weights["frequency"],
            "contribution": round(freq_score * norm_weights["frequency"], 2),
            "rationale": f"{inp.evidence_count} unique supporting discussions observed (frequency != market size)",
        },
        "growth": {
            "score": round(growth_score, 1),
            "weight": norm_weights["growth"],
            "contribution": round(growth_score * norm_weights["growth"], 2),
            "rationale": growth_note,
        },
        "severity": {
            "score": round(severity_score, 1),
            "weight": norm_weights["severity"],
            "contribution": round(severity_score * norm_weights["severity"], 2),
            "rationale": f"Deterministic pain severity estimate ({severity_score:.1f}/100)",
        },
        "evidence_quality": {
            "score": round(quality_score, 1),
            "weight": norm_weights["evidence_quality"],
            "contribution": round(quality_score * norm_weights["evidence_quality"], 2),
            "rationale": f"{inp.unique_source_count} distinct source(s), workaround evidence={'yes' if inp.has_workarounds else 'no'}",
        },
        "dissatisfaction": {
            "score": round(dissatisfaction_score, 1),
            "weight": norm_weights["dissatisfaction"],
            "contribution": round(dissatisfaction_score * norm_weights["dissatisfaction"], 2),
            "rationale": f"{inp.negative_ratio * 100:.0f}% of linked discussions express frustration or dissatisfaction",
        },
        "commercial_intent": {
            "score": round(commercial_score, 1),
            "weight": norm_weights["commercial_intent"],
            "contribution": round(commercial_score * norm_weights["commercial_intent"], 2),
            "rationale": f"{inp.wtp_evidence_count} of {inp.evidence_count} records contain pricing/willingness-to-pay signals",
        },
        "whitespace": {
            "score": round(whitespace_score, 1),
            "weight": norm_weights["whitespace"],
            "contribution": round(whitespace_score * norm_weights["whitespace"], 2),
            "rationale": whitespace_note,
        },
    }

    total = round(sum(d["contribution"] for d in dimensions.values()), 1)
    explanation = (
        f"Weighted score {total}/100 computed from {inp.evidence_count} linked evidence records across "
        f"{inp.unique_source_count} source(s). Scores measure observed signal strength, not guaranteed profitability."
    )
    return ScoreOutput(
        status="scored",
        total_score=total,
        dimensions=dimensions,
        weights=norm_weights,
        explanation=explanation,
    )
