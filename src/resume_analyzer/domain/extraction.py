"""Typed models for evidence-grounded resume and job extraction."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Iterable


class MentionStatus(str, Enum):
    CONFIRMED = "confirmed"
    UNCERTAIN = "uncertain"
    MISSING = "missing"


class MatchStatus(str, Enum):
    MATCHED = "matched"
    MISSING = "missing"
    UNCERTAIN = "uncertain"


class RequirementPriority(str, Enum):
    REQUIRED = "required"
    PREFERRED = "preferred"


@dataclass(frozen=True, slots=True)
class SkillEvidence:
    canonical_name: str
    status: MentionStatus
    evidence: tuple[str, ...]
    alias_matches: tuple[str, ...] = ()
    mention_count: int = 0
    requirement_priority: RequirementPriority | None = None


@dataclass(frozen=True, slots=True)
class EducationEvidence:
    text: str
    evidence: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class ExperienceEvidence:
    text: str
    evidence: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class ResumeExtraction:
    text: str
    skills: tuple[SkillEvidence, ...]
    education: tuple[EducationEvidence, ...]
    experience: tuple[ExperienceEvidence, ...]


@dataclass(frozen=True, slots=True)
class JobRequirements:
    text: str
    required_skills: tuple[SkillEvidence, ...]
    preferred_skills: tuple[SkillEvidence, ...]
    uncertain_skills: tuple[SkillEvidence, ...] = ()


@dataclass(frozen=True, slots=True)
class ResumeJobEvidence:
    matched_skills: tuple[SkillEvidence, ...]
    missing_skills: tuple[SkillEvidence, ...]
    uncertain_skills: tuple[SkillEvidence, ...]


def deduplicate_skills(skills: Iterable[SkillEvidence]) -> tuple[SkillEvidence, ...]:
    """Deduplicate skills by canonical name, preserving first-seen order."""

    by_name: dict[str, SkillEvidence] = {}
    for skill in skills:
        existing = by_name.get(skill.canonical_name)
        if existing is None:
            by_name[skill.canonical_name] = skill
            continue
        evidence = tuple(dict.fromkeys(existing.evidence + skill.evidence))
        aliases = tuple(dict.fromkeys(existing.alias_matches + skill.alias_matches))
        by_name[skill.canonical_name] = SkillEvidence(
            canonical_name=existing.canonical_name,
            status=existing.status,
            evidence=evidence,
            alias_matches=aliases,
            mention_count=existing.mention_count + skill.mention_count,
            requirement_priority=(
                RequirementPriority.REQUIRED
                if existing.requirement_priority == RequirementPriority.REQUIRED
                or skill.requirement_priority == RequirementPriority.REQUIRED
                else existing.requirement_priority or skill.requirement_priority
            ),
        )
    return tuple(by_name.values())
