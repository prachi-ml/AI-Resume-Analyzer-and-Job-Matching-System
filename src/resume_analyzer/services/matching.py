"""Explainable baseline matching using evidence and TF-IDF cosine similarity."""

from __future__ import annotations

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from resume_analyzer.domain.extraction import (
    MatchStatus,
    RequirementPriority,
    ResumeExtraction,
    ResumeJobEvidence,
)
from resume_analyzer.domain.matching import (
    BaselineMatchResult,
    ScoreComponent,
    SkillMatch,
)


SKILL_COVERAGE_WEIGHT = 0.60
TEXT_SIMILARITY_WEIGHT = 0.40
REQUIRED_COVERAGE_WEIGHT = 0.70
PREFERRED_COVERAGE_WEIGHT = 0.30
ADVISORY_DISCLAIMER = (
    "This score is informational only and must not be used as a probability "
    "of being hired or as an automatic hiring or rejection decision."
)


def _text_similarity(resume_text: str, job_text: str) -> float:
    if not resume_text.strip() or not job_text.strip():
        return 0.0

    try:
        matrix = TfidfVectorizer(stop_words="english").fit_transform(
            [resume_text, job_text]
        )
    except ValueError:
        return 0.0

    if matrix.shape[1] == 0:
        return 0.0

    score = float(cosine_similarity(matrix[0:1], matrix[1:2])[0][0])
    return min(1.0, max(0.0, score))


def _skill_matches(
    evidence: ResumeJobEvidence,
) -> tuple[
    tuple[SkillMatch, ...],
    tuple[SkillMatch, ...],
    tuple[SkillMatch, ...],
]:
    matched: list[SkillMatch] = []
    missing: list[SkillMatch] = []
    uncertain: list[SkillMatch] = []

    for skill in evidence.matched_skills:
        priority = skill.requirement_priority or RequirementPriority.PREFERRED
        matched.append(
            SkillMatch(
                skill=skill,
                match_status=MatchStatus.MATCHED,
                requirement_priority=priority,
            )
        )
    for skill in evidence.missing_skills:
        priority = skill.requirement_priority or RequirementPriority.PREFERRED
        missing.append(
            SkillMatch(
                skill=skill,
                match_status=MatchStatus.MISSING,
                requirement_priority=priority,
            )
        )
    for skill in evidence.uncertain_skills:
        priority = skill.requirement_priority or RequirementPriority.PREFERRED
        uncertain.append(
            SkillMatch(
                skill=skill,
                match_status=MatchStatus.UNCERTAIN,
                requirement_priority=priority,
            )
        )
    return tuple(matched), tuple(missing), tuple(uncertain)


def calculate_baseline_match(
    resume: ResumeExtraction,
    job_text: str,
    evidence: ResumeJobEvidence,
) -> BaselineMatchResult:
    """Calculate separate skill-coverage and TF-IDF text-similarity scores."""

    matched, missing, uncertain = _skill_matches(evidence)

    required_count = sum(
        1
        for skill_match in (*matched, *missing, *uncertain)
        if skill_match.requirement_priority == RequirementPriority.REQUIRED
    )
    preferred_count = sum(
        1
        for skill_match in (*matched, *missing, *uncertain)
        if skill_match.requirement_priority == RequirementPriority.PREFERRED
    )
    matched_required_count = sum(
        1
        for skill_match in matched
        if skill_match.requirement_priority == RequirementPriority.REQUIRED
    )
    matched_preferred_count = sum(
        1
        for skill_match in matched
        if skill_match.requirement_priority == RequirementPriority.PREFERRED
    )

    required_coverage = (
        matched_required_count / required_count if required_count else 0.0
    )
    preferred_coverage = (
        matched_preferred_count / preferred_count if preferred_count else 0.0
    )

    if required_count and preferred_count:
        skill_coverage = (
            REQUIRED_COVERAGE_WEIGHT * required_coverage
            + PREFERRED_COVERAGE_WEIGHT * preferred_coverage
        )
    elif required_count:
        skill_coverage = required_coverage
    elif preferred_count:
        skill_coverage = preferred_coverage
    else:
        skill_coverage = 0.0

    text_similarity = _text_similarity(resume.text, job_text)
    overall_score = (
        SKILL_COVERAGE_WEIGHT * skill_coverage
        + TEXT_SIMILARITY_WEIGHT * text_similarity
    )

    skill_coverage = min(1.0, max(0.0, skill_coverage))
    required_coverage = min(1.0, max(0.0, required_coverage))
    preferred_coverage = min(1.0, max(0.0, preferred_coverage))
    overall_score = min(1.0, max(0.0, overall_score))

    if required_count and preferred_count:
        required_weight = SKILL_COVERAGE_WEIGHT * REQUIRED_COVERAGE_WEIGHT
        preferred_weight = SKILL_COVERAGE_WEIGHT * PREFERRED_COVERAGE_WEIGHT
    elif required_count:
        required_weight = SKILL_COVERAGE_WEIGHT
        preferred_weight = 0.0
    elif preferred_count:
        required_weight = 0.0
        preferred_weight = SKILL_COVERAGE_WEIGHT
    else:
        required_weight = 0.0
        preferred_weight = 0.0

    score_breakdown = (
        ScoreComponent(
            name="required_skill_coverage",
            value=required_coverage,
            weight=required_weight,
            contribution=required_weight * required_coverage,
            explanation=(
                f"{matched_required_count} of {required_count} required skills were matched."
            ),
        ),
        ScoreComponent(
            name="preferred_skill_coverage",
            value=preferred_coverage,
            weight=preferred_weight,
            contribution=preferred_weight * preferred_coverage,
            explanation=(
                f"{matched_preferred_count} of {preferred_count} preferred skills were matched."
            ),
        ),
        ScoreComponent(
            name="text_similarity",
            value=text_similarity,
            weight=TEXT_SIMILARITY_WEIGHT,
            contribution=TEXT_SIMILARITY_WEIGHT * text_similarity,
            explanation=(
                "TF-IDF cosine similarity is separate from evidence-based skill matching."
            ),
        ),
    )

    return BaselineMatchResult(
        skill_coverage=skill_coverage,
        required_skill_coverage=required_coverage,
        preferred_skill_coverage=preferred_coverage,
        text_similarity=text_similarity,
        overall_score=overall_score,
        matched_skills=matched,
        missing_skills=missing,
        uncertain_skills=uncertain,
        required_skill_count=required_count,
        preferred_skill_count=preferred_count,
        matched_required_count=matched_required_count,
        matched_preferred_count=matched_preferred_count,
        score_breakdown=score_breakdown,
        advisory_disclaimer=ADVISORY_DISCLAIMER,
    )
