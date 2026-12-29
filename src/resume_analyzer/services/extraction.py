"""Conservative extraction of skills, education and experience from text."""

from __future__ import annotations

import re
from functools import lru_cache

import spacy
from spacy.language import Language

from resume_analyzer.domain.extraction import (
    EducationEvidence,
    ExperienceEvidence,
    JobRequirements,
    MentionStatus,
    RequirementPriority,
    ResumeExtraction,
    ResumeJobEvidence,
    SkillEvidence,
    deduplicate_skills,
)
from resume_analyzer.services.skills import DEFAULT_SKILL_CATALOG, SkillCatalog


NEGATION_PATTERN = re.compile(
    r"\b(no|not|never|without|lacks?|lack of|unfamiliar with|not familiar with)\b",
    re.IGNORECASE,
)
UNCERTAINTY_PATTERN = re.compile(
    r"\b(preferred|nice to have|desired|bonus|optional|familiarity|exposure|"
    r"basic knowledge|seeking|willing to learn)\b",
    re.IGNORECASE,
)
DEGREE_PATTERN = re.compile(
    r"\b("
    r"B(?:achelor(?:['’]s)?|[.]?[sS]c|[.]?[aA]|[.]?[eE])"
    r"|M(?:aster(?:['’]s)?|[.]?[sS]c|[.]?[aA]|[.]?[bB]?[aA])"
    r"|Ph[.]?\s*D[.]?|Associate(?:['’]s)?|Diploma|Degree"
    r"|B(?:\.?A|\.?S|\.?E|\.?Tech)"
    r"|M(?:\.?A|\.?S|\.?E|\.?Tech|\.?BA)"
    r")\b",
    re.IGNORECASE,
)
EXPERIENCE_PATTERN = re.compile(
    r"(?<!\d)(\d+(?:[.]\d+)?)\s*\+?\s*(?:years?|yrs?)"
    r"(?=\s+(?:of\s+)?(?:experience|work|professional|industry)\b)",
    re.IGNORECASE,
)


@lru_cache(maxsize=2)
def _load_spacy_model(model_name: str) -> Language:
    return spacy.load(model_name)


def _sentence_spans(text: str, model_name: str) -> list[str]:
    if not text.strip():
        return []
    nlp = _load_spacy_model(model_name)
    doc = nlp(text)
    if doc.sents:
        return [sent.text.strip() for sent in doc.sents if sent.text.strip()]
    return [line.strip() for line in text.splitlines() if line.strip()]


def _line_or_sentence_evidence(text: str, match_start: int, match_end: int) -> str:
    lines = text.splitlines()
    offset = 0
    for line in lines:
        line_end = offset + len(line)
        if offset <= match_start <= line_end or offset <= match_end <= line_end:
            cleaned = line.strip()
            if cleaned:
                return cleaned[:500]
        offset = line_end + 1

    left = max(0, match_start - 80)
    right = min(len(text), match_end + 80)
    return " ".join(text[left:right].split())[:500]


def _extract_skill_mentions(
    text: str,
    catalog: SkillCatalog,
    model_name: str,
) -> tuple[SkillEvidence, ...]:
    if not text.strip():
        return ()

    found: dict[str, SkillEvidence] = {}
    sentences = _sentence_spans(text, model_name)
    if not sentences:
        sentences = [text]

    for canonical, aliases in catalog.alias_patterns().items():
        matches: dict[tuple[int, int, int], str] = {}
        mention_intervals: dict[int, list[tuple[int, int]]] = {}
        evidence_set: set[str] = set()
        contexts: list[str] = []
        alias_matches: set[str] = set()
        for alias in aliases:
            pattern = re.compile(
                re.escape(alias),
                re.IGNORECASE,
            )
            if alias.replace(".", "").isalnum():
                pattern = re.compile(
                    rf"(?<![A-Za-z0-9]){re.escape(alias)}(?![A-Za-z0-9])",
                    re.IGNORECASE,
                )
            for sentence_index, sentence in enumerate(sentences):
                for match in pattern.finditer(sentence):
                    evidence = " ".join(sentence.split())[:500]
                    evidence_set.add(evidence)
                    matches[(sentence_index, match.start(), match.end())] = alias
                    alias_matches.add(alias)

                    sentence_intervals = mention_intervals.setdefault(sentence_index, [])
                    overlapping_index = next(
                        (
                            index
                            for index, (start, end) in enumerate(sentence_intervals)
                            if max(start, match.start()) < min(end, match.end())
                        ),
                        None,
                    )
                    if overlapping_index is None:
                        sentence_intervals.append((match.start(), match.end()))
                    else:
                        start, end = sentence_intervals[overlapping_index]
                        sentence_intervals[overlapping_index] = (
                            min(start, match.start()),
                            max(end, match.end()),
                        )

                    context_start = max(0, match.start() - 50)
                    context_end = min(len(sentence), match.end() + 50)
                    contexts.append(sentence[context_start:context_end])

        if not matches:
            continue

        status = MentionStatus.CONFIRMED
        for context in contexts:
            if NEGATION_PATTERN.search(context):
                status = MentionStatus.UNCERTAIN
                break
            if UNCERTAINTY_PATTERN.search(context):
                status = MentionStatus.UNCERTAIN

        found[canonical] = SkillEvidence(
            canonical_name=canonical,
            status=status,
            evidence=tuple(sorted(evidence_set)),
            alias_matches=tuple(sorted(alias_matches)),
            mention_count=sum(
                len(sentence_intervals)
                for sentence_intervals in mention_intervals.values()
            ),
        )

    return deduplicate_skills(found.values())


def _split_job_sections(text: str) -> tuple[str, str]:
    text = text.strip()
    required_markers = re.compile(
        r"(?im)^\s*(required|requirements|must have|essential)\s*:?\s*$"
    )
    preferred_markers = re.compile(
        r"(?im)^\s*(preferred|nice to have|desired|optional|bonus)\s*:?\s*$"
    )

    preferred_match = preferred_markers.search(text)
    preferred_text = text[preferred_match.start():] if preferred_match else ""

    required_match = required_markers.search(text)
    if required_match:
        required_end = preferred_match.start() if preferred_match else len(text)
        required_text = text[required_match.end():required_end]
    else:
        required_text = "" if preferred_match else text

    return required_text, preferred_text


def extract_resume(
    text: str,
    *,
    catalog: SkillCatalog = DEFAULT_SKILL_CATALOG,
    spacy_model: str = "en_core_web_sm",
) -> ResumeExtraction:
    """Extract explicit resume skills, education and experience evidence."""

    skills = _extract_skill_mentions(text, catalog, spacy_model)

    education: list[EducationEvidence] = []
    seen_education: set[str] = set()
    if text.strip():
        nlp = _load_spacy_model(spacy_model)
        doc = nlp(text)
        for sent in doc.sents:
            line = sent.text.strip()
            if not line or not DEGREE_PATTERN.search(line):
                continue
            normalized = " ".join(line.split())
            if normalized not in seen_education:
                seen_education.add(normalized)
                education.append(
                    EducationEvidence(
                        text=normalized[:500],
                        evidence=(normalized[:500],),
                    )
                )

    experience: list[ExperienceEvidence] = []
    seen_experience: set[str] = set()
    for match in EXPERIENCE_PATTERN.finditer(text):
        line = _line_or_sentence_evidence(text, match.start(), match.end())
        normalized = " ".join(line.split())
        if normalized not in seen_experience:
            seen_experience.add(normalized)
            experience.append(
                ExperienceEvidence(
                    text=normalized[:500],
                    evidence=(normalized[:500],),
                )
            )

    return ResumeExtraction(
        text=text,
        skills=skills,
        education=tuple(education),
        experience=tuple(experience),
    )


def extract_job_requirements(
    text: str,
    *,
    catalog: SkillCatalog = DEFAULT_SKILL_CATALOG,
    spacy_model: str = "en_core_web_sm",
) -> JobRequirements:
    """Separate required and preferred skill evidence from a job description."""

    required_text, preferred_text = _split_job_sections(text)
    required = _extract_skill_mentions(
        required_text,
        catalog,
        spacy_model,
    )
    preferred = _extract_skill_mentions(
        preferred_text,
        catalog,
        spacy_model,
    )

    if not re.search(
        r"(?im)^\s*(required|requirements|must have|essential)\s*:?",
        text,
    ) and not preferred_text:
        whole_text = _extract_skill_mentions(text, catalog, spacy_model)
        required = whole_text
        preferred = ()

    required = tuple(
        SkillEvidence(
            canonical_name=skill.canonical_name,
            status=skill.status,
            evidence=skill.evidence,
            alias_matches=skill.alias_matches,
            mention_count=skill.mention_count,
            requirement_priority=RequirementPriority.REQUIRED,
        )
        for skill in deduplicate_skills(required)
    )
    preferred = tuple(
        SkillEvidence(
            canonical_name=skill.canonical_name,
            status=skill.status,
            evidence=skill.evidence,
            alias_matches=skill.alias_matches,
            mention_count=skill.mention_count,
            requirement_priority=RequirementPriority.PREFERRED,
        )
        for skill in deduplicate_skills(preferred)
    )

    uncertain = tuple(
        skill for skill in (*required, *preferred) if skill.status == MentionStatus.UNCERTAIN
    )
    return JobRequirements(
        text=text,
        required_skills=deduplicate_skills(required),
        preferred_skills=deduplicate_skills(preferred),
        uncertain_skills=deduplicate_skills(uncertain),
    )


def compare_resume_to_job(
    resume: ResumeExtraction,
    job: JobRequirements,
) -> ResumeJobEvidence:
    """Classify job skills as matched, missing or uncertain using resume evidence."""

    resume_confirmed = {
        skill.canonical_name
        for skill in resume.skills
        if skill.status == MentionStatus.CONFIRMED
    }
    resume_uncertain = {
        skill.canonical_name
        for skill in resume.skills
        if skill.status == MentionStatus.UNCERTAIN
    }

    matched: list[SkillEvidence] = []
    missing: list[SkillEvidence] = []
    uncertain: list[SkillEvidence] = []
    for skill in deduplicate_skills((*job.required_skills, *job.preferred_skills)):
        if skill.canonical_name in resume_confirmed:
            matched.append(skill)
        elif skill.canonical_name in resume_uncertain:
            uncertain.append(skill)
        elif skill.status == MentionStatus.UNCERTAIN:
            uncertain.append(skill)
        else:
            missing.append(
                SkillEvidence(
                    canonical_name=skill.canonical_name,
                    status=MentionStatus.MISSING,
                    evidence=(),
                    alias_matches=skill.alias_matches,
                    mention_count=0,
                    requirement_priority=skill.requirement_priority,
                )
            )
    return ResumeJobEvidence(
        matched_skills=tuple(matched),
        missing_skills=tuple(missing),
        uncertain_skills=tuple(uncertain),
    )
