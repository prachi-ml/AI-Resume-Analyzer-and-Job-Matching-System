
"""Typed models for semantic resume matching."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class SemanticMatchResult:
    """Result of combining baseline and semantic matching."""

    semantic_similarity: float | None
    hybrid_score: float
    baseline_score: float
    semantic_weight: float
    baseline_weight: float
    model_name: str
    scoring_mode: str
    explanation: str
    advisory_disclaimer: str
