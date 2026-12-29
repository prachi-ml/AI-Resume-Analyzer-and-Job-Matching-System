"""Typed domain models and advisory matching rules."""

from resume_analyzer.domain.extraction import (
    EducationEvidence,
    ExperienceEvidence,
    JobRequirements,
    MatchStatus,
    MentionStatus,
    RequirementPriority,
    ResumeExtraction,
    ResumeJobEvidence,
    SkillEvidence,
)
from resume_analyzer.domain.matching import BaselineMatchResult, ScoreComponent, SkillMatch

__all__ = [
    "EducationEvidence",
    "ExperienceEvidence",
    "JobRequirements",
    "MatchStatus",
    "MentionStatus",
    "RequirementPriority",
    "ResumeExtraction",
    "ResumeJobEvidence",
    "SkillEvidence",
    "BaselineMatchResult",
    "ScoreComponent",
    "SkillMatch",
]
