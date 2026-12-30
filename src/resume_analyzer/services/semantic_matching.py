
"""Semantic resume matching using Sentence Transformers."""

from __future__ import annotations

from collections.abc import Callable
from functools import lru_cache
from typing import Protocol

import numpy as np
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity

from resume_analyzer.config import get_settings
from resume_analyzer.domain.matching import BaselineMatchResult
from resume_analyzer.domain.semantic_matching import SemanticMatchResult


BASELINE_WEIGHT = 0.80
SEMANTIC_WEIGHT = 0.20

ADVISORY_DISCLAIMER = (
    "This score is informational only. Semantic similarity does not prove "
    "that a candidate possesses a skill and must not be used as an automatic "
    "hiring or rejection decision."
)


class Encoder(Protocol):
    """Minimal interface required from a sentence encoder."""

    def encode(self, sentences: list[str]) -> np.ndarray:
        ...


@lru_cache(maxsize=2)
def _load_model(model_name: str) -> SentenceTransformer:
    """Load and cache the configured embedding model."""

    return SentenceTransformer(model_name, device="cpu")


def _calculate_semantic_similarity(
    resume_text: str,
    job_text: str,
    encoder: Encoder,
) -> float:
    """Calculate cosine similarity between two document embeddings."""

    embeddings = np.asarray(
        encoder.encode([resume_text, job_text]),
        dtype=float,
    )

    if embeddings.ndim != 2 or embeddings.shape[0] != 2:
        raise ValueError("Encoder must return exactly two embedding vectors.")

    if not np.isfinite(embeddings).all():
        raise ValueError("Encoder returned non-finite embedding values.")

    if np.linalg.norm(embeddings[0]) == 0 or np.linalg.norm(embeddings[1]) == 0:
        return 0.0

    similarity = float(
        cosine_similarity(embeddings[0:1], embeddings[1:2])[0][0]
    )

    # Cosine similarity can be negative. Keep the displayed score in [0, 1].
    return min(1.0, max(0.0, similarity))


def calculate_semantic_match(
    resume_text: str,
    job_text: str,
    baseline: BaselineMatchResult,
    encoder: Encoder | None = None,
    model_name: str | None = None,
) -> SemanticMatchResult:
    """Calculate a hybrid score, falling back safely to the baseline."""

    configured_model = model_name or get_settings().sentence_transformer_model

    if not resume_text.strip() or not job_text.strip():
        return _baseline_fallback(
            baseline=baseline,
            model_name=configured_model,
            explanation="Semantic matching skipped because one or both documents are empty.",
        )

    try:
        active_encoder = encoder or _load_model(configured_model)
        semantic_score = _calculate_semantic_similarity(
            resume_text,
            job_text,
            active_encoder,
        )
    except Exception:
        return _baseline_fallback(
            baseline=baseline,
            model_name=configured_model,
            explanation=(
                "Semantic matching was unavailable. The existing baseline "
                "score was retained."
            ),
        )

    hybrid_score = (
        BASELINE_WEIGHT * baseline.overall_score
        + SEMANTIC_WEIGHT * semantic_score
    )
    hybrid_score = min(1.0, max(0.0, hybrid_score))

    return SemanticMatchResult(
        semantic_similarity=semantic_score,
        hybrid_score=hybrid_score,
        baseline_score=baseline.overall_score,
        semantic_weight=SEMANTIC_WEIGHT,
        baseline_weight=BASELINE_WEIGHT,
        model_name=configured_model,
        scoring_mode="hybrid",
        explanation=(
            "The hybrid score combines evidence-based baseline matching "
            "with document-level semantic similarity."
        ),
        advisory_disclaimer=ADVISORY_DISCLAIMER,
    )


def _baseline_fallback(
    baseline: BaselineMatchResult,
    model_name: str,
    explanation: str,
) -> SemanticMatchResult:
    """Return the unchanged baseline score when semantic matching fails."""

    return SemanticMatchResult(
        semantic_similarity=None,
        hybrid_score=baseline.overall_score,
        baseline_score=baseline.overall_score,
        semantic_weight=0.0,
        baseline_weight=1.0,
        model_name=model_name,
        scoring_mode="baseline_fallback",
        explanation=explanation,
        advisory_disclaimer=ADVISORY_DISCLAIMER,
    )
