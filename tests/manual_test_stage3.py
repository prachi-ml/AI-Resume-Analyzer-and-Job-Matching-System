"""Manual end-to-end smoke test for Stage 3 resume and job extraction."""

from pathlib import Path

from resume_analyzer.services.extraction import (
    compare_resume_to_job,
    extract_job_requirements,
    extract_resume,
)
from resume_analyzer.services.parsing import parse_resume_document


PROJECT_ROOT = Path(__file__).resolve().parents[1]
FIXTURE_DIRECTORY = PROJECT_ROOT / "tests" / "fixtures"

JOB_DESCRIPTION = """\
Synthetic AI/ML Engineer Position

We are hiring for a synthetic training project, not a real employment position.

Required:
The candidate should have Python and SQL experience.
Knowledge of scikit-learn and Pandas is required.
Experience with Git and Docker is required.
The role uses PyTorch and Machine Learning.

Preferred:
Experience with TensorFlow and Kubernetes is nice to have.
Exposure to AWS, Apache Airflow and FastAPI is optional.
"""


def print_skill_list(title: str, skills: tuple[object, ...]) -> None:
    print(f"\n{title}")
    if not skills:
        print("- None extracted")
        return
    for skill in skills:
        evidence = getattr(skill, "evidence", ())
        status = getattr(skill, "status", None)
        mention_count = getattr(skill, "mention_count", 0)
        alias_matches = getattr(skill, "alias_matches", ())

        label = skill.canonical_name
        details = [
            f"status={status.value if status else 'n/a'}",
            f"mentions={mention_count}",
        ]
        if alias_matches:
            details.append(f"aliases={', '.join(alias_matches)}")
        print(f"- {label} ({'; '.join(details)})")
        if evidence:
            for snippet in evidence:
                print(f"    Evidence: {snippet}")


def run_manual_test(filename: str, content_type: str) -> None:
    fixture_path = FIXTURE_DIRECTORY / filename
    print("\n" + "=" * 72)
    print(f"STAGE 3 MANUAL TEST: {filename}")
    print("=" * 72)

    parsed = parse_resume_document(
        filename=filename,
        data=fixture_path.read_bytes(),
        content_type=content_type,
    )
    resume = extract_resume(parsed.text)
    job = extract_job_requirements(JOB_DESCRIPTION)
    evidence = compare_resume_to_job(resume, job)

    preview = parsed.text[:500].replace("\n", " ")
    print("\nExtracted resume text preview:")
    print(preview if preview else "- No text extracted")

    print_skill_list("Extracted candidate skills:", resume.skills)

    print("\nExtracted education:")
    if resume.education:
        for education in resume.education:
            print(f"- {education.text}")
            for snippet in education.evidence:
                print(f"    Evidence: {snippet}")
    else:
        print("- None explicitly extracted")

    print("\nExtracted experience:")
    if resume.experience:
        for experience in resume.experience:
            print(f"- {experience.text}")
            for snippet in experience.evidence:
                print(f"    Evidence: {snippet}")
    else:
        print("- None explicitly extracted")

    print_skill_list("Required job skills:", job.required_skills)
    print_skill_list("Preferred job skills:", job.preferred_skills)
    print_skill_list("Matched skills:", evidence.matched_skills)
    print_skill_list("Missing skills:", evidence.missing_skills)
    print_skill_list("Uncertain skills:", evidence.uncertain_skills)


def main() -> None:
    run_manual_test(
        "synthetic_resume.pdf",
        "application/pdf",
    )
    run_manual_test(
        "synthetic_resume.docx",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    )


if __name__ == "__main__":
    main()
