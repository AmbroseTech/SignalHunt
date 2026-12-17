"""Semantic similarity matching and duplicate problem detection using TF-IDF cosine similarity."""
from typing import Optional

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


def find_most_similar_problem(
    candidate_text: str,
    existing_problems: list[tuple[str, str]],
    threshold: float = 0.38,
) -> tuple[Optional[str], float]:
    """Return (problem_id, similarity_score) for the closest existing problem above threshold.

    Uses TF-IDF with bigrams and sublinear term frequency so unrelated problems
    sharing a single generic keyword are not incorrectly merged.
    """
    if not candidate_text.strip() or not existing_problems:
        return None, 0.0

    ids = [pid for pid, _ in existing_problems]
    corpus = [text for _, text in existing_problems] + [candidate_text]

    vectorizer = TfidfVectorizer(
        stop_words="english",
        ngram_range=(1, 2),
        sublinear_tf=True,
        min_df=1,
    )
    try:
        matrix = vectorizer.fit_transform(corpus)
    except ValueError:
        return None, 0.0

    sims = cosine_similarity(matrix[-1], matrix[:-1]).flatten()
    if len(sims) == 0:
        return None, 0.0

    best_idx = int(sims.argmax())
    best_score = float(sims[best_idx])
    if best_score >= threshold:
        return ids[best_idx], round(best_score, 4)
    return None, round(best_score, 4)
