"""Typed models for explainable baseline resume matching."""

from __future__ import annotations

from dataclasses import dataclass

from resume_analyzer.domain.extraction import MatchStatus, RequirementPriority, SkillEvidence


@dataclass(frozen=True, slots=True)
class SkillMatch:
    skill: SkillEvidence
    match_status: MatchStatus
    requirement_priority: RequirementPriority


@dataclass(frozen=True, slots=True)
class ScoreComponent:
    name: str
    value: float
    weight: float
    contribution: float
    explanation: str


@dataclass(frozen=True, slots=True)
class BaselineMatchResult:
    skill_coverage: float
    required_skill_coverage: float
    preferred_skill_coverage: float
    text_similarity: float
    overall_score: float
    matched_skills: tuple[SkillMatch, ...]
    missing_skills: tuple[SkillMatch, ...]
    uncertain_skills: tuple[SkillMatch, ...]
    required_skill_count: int
    preferred_skill_count: int
    matched_required_count: int
    matched_preferred_count: int
    score_breakdown: tuple[ScoreComponent, ...]
    advisory_disclaimer: str
