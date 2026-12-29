import unittest

from resume_analyzer.domain.extraction import MentionStatus
from resume_analyzer.domain.extraction import RequirementPriority
from resume_analyzer.services.extraction import (
    compare_resume_to_job,
    extract_job_requirements,
    extract_resume,
)
from resume_analyzer.services.skills import SkillCatalog


class ResumeAndJobExtractionTests(unittest.TestCase):
    def test_exact_skill_matches_preserve_evidence(self) -> None:
        result = extract_resume(
            "Synthetic candidate. Skilled in Python, SQL, and Docker."
        )
        skills = {skill.canonical_name: skill for skill in result.skills}

        self.assertIn("Python", skills)
        self.assertIn("SQL", skills)
        self.assertIn("Docker", skills)
        self.assertEqual(skills["Python"].status, MentionStatus.CONFIRMED)
        self.assertTrue(skills["Python"].evidence)
        self.assertIn("Python", skills["Python"].evidence[0])

    def test_aliases_normalize_to_canonical_skill(self) -> None:
        result = extract_resume(
            "Portfolio projects use sklearn, scikit learn, and Postgres."
        )
        skills = {skill.canonical_name: skill for skill in result.skills}

        self.assertIn("scikit-learn", skills)
        self.assertIn("PostgreSQL", skills)
        self.assertGreaterEqual(skills["scikit-learn"].mention_count, 2)

    def test_duplicate_mentions_are_counted_and_deduplicated(self) -> None:
        result = extract_resume(
            "Python project one. Python project two. Python project three."
        )
        python = next(
            skill for skill in result.skills if skill.canonical_name == "Python"
        )

        self.assertEqual(python.mention_count, 3)
        self.assertEqual(len(python.evidence), 3)

    def test_negated_skill_is_uncertain_not_confirmed(self) -> None:
        result = extract_resume(
            "Python is used in projects. I have no experience with TensorFlow."
        )
        skills = {skill.canonical_name: skill for skill in result.skills}

        self.assertEqual(skills["Python"].status, MentionStatus.CONFIRMED)
        self.assertEqual(skills["TensorFlow"].status, MentionStatus.UNCERTAIN)

    def test_custom_catalog_can_add_domain_skills(self) -> None:
        catalog = SkillCatalog(
            aliases={
                "Bioinformatics": ("computational biology", "bioinformatics"),
                "Python": ("py",),
            }
        )
        result = extract_resume(
            "Used computational biology workflows in a synthetic study.",
            catalog=catalog,
        )

        skills = {skill.canonical_name: skill for skill in result.skills}
        self.assertIn("Bioinformatics", skills)

    def test_required_and_preferred_job_skills_are_separated(self) -> None:
        result = extract_job_requirements(
            """
            Required:
            Python and SQL are required. Experience with Docker is required.

            Preferred:
            TensorFlow or Kubernetes is nice to have.
            """
        )

        required = {skill.canonical_name: skill for skill in result.required_skills}
        preferred = {skill.canonical_name: skill for skill in result.preferred_skills}
        self.assertIn("Python", required)
        self.assertIn("SQL", required)
        self.assertIn("Docker", required)
        self.assertIn("TensorFlow", preferred)
        self.assertIn("Kubernetes", preferred)
        self.assertTrue(
            all(
                skill.status == MentionStatus.UNCERTAIN
                for skill in preferred.values()
            )
        )

    def test_job_description_without_headings_extracts_whole_text(self) -> None:
        result = extract_job_requirements(
            "Synthetic role requires Java, PostgreSQL and Git."
        )

        names = {skill.canonical_name for skill in result.required_skills}
        self.assertEqual(names, {"Java", "PostgreSQL", "Git"})

    def test_missing_and_uncertain_resume_job_evidence(self) -> None:
        resume = extract_resume(
            "Python portfolio. No experience with Docker."
        )
        job = extract_job_requirements(
            "Required: Python, Docker, Kubernetes. Preferred: TensorFlow."
        )
        evidence = compare_resume_to_job(resume, job)

        matched = {skill.canonical_name for skill in evidence.matched_skills}
        missing = {skill.canonical_name for skill in evidence.missing_skills}
        uncertain = {skill.canonical_name for skill in evidence.uncertain_skills}
        self.assertIn("Python", matched)
        self.assertIn("Kubernetes", missing)
        self.assertIn("TensorFlow", uncertain)
        self.assertIn("Docker", uncertain)

    def test_explicit_education_is_extracted(self) -> None:
        result = extract_resume(
            "Education\n"
            "Bachelor of Science in Computer Science\n"
            "Participated in a synthetic project.\n"
        )

        self.assertEqual(len(result.education), 1)
        self.assertIn("Bachelor of Science", result.education[0].text)

    def test_years_of_experience_only_when_explicit(self) -> None:
        result = extract_resume(
            "5 years of experience in Python.\n"
            "Worked on fictional synthetic projects."
        )

        self.assertEqual(len(result.experience), 1)
        self.assertIn("5 years", result.experience[0].text)

    def test_unqualified_years_or_dates_are_not_experience(self) -> None:
        result = extract_resume(
            "Python\n2024\nWorked on a portfolio project."
        )

        self.assertEqual(result.experience, ())

    def test_empty_and_whitespace_input_are_safe(self) -> None:
        resume = extract_resume("   \n\t")
        job = extract_job_requirements("")

        self.assertEqual(resume.skills, ())
        self.assertEqual(resume.education, ())
        self.assertEqual(resume.experience, ())
        self.assertEqual(job.required_skills, ())
        self.assertEqual(job.preferred_skills, ())

    def test_unusual_symbols_and_repeated_aliases_do_not_crash(self) -> None:
        text = "C++/C#/Node.js/.NET; sklearn, sklearn, sklearn!!!"
        result = extract_resume(text)
        names = {skill.canonical_name for skill in result.skills}

        self.assertIn("C++", names)
        self.assertIn("C#", names)
        self.assertIn("Node.js", names)
        self.assertIn(".NET", names)
        self.assertIn("scikit-learn", names)

    def test_required_skills_in_one_sentence_are_not_cross_contaminated(self) -> None:
        result = extract_job_requirements(
            "Required:\nThe role uses PyTorch and Machine Learning."
        )
        skills = {skill.canonical_name: skill for skill in result.required_skills}

        self.assertEqual(skills["PyTorch"].status, MentionStatus.CONFIRMED)
        self.assertEqual(skills["Machine Learning"].status, MentionStatus.CONFIRMED)

    def test_overlapping_aliases_are_counted_as_one_mention(self) -> None:
        result = extract_resume(
            "Experience with Apache Airflow in a synthetic project."
        )
        airflow = next(
            skill
            for skill in result.skills
            if skill.canonical_name == "Apache Airflow"
        )

        self.assertEqual(airflow.mention_count, 1)

    def test_preferred_skills_keep_priority_but_are_not_uncertain(self) -> None:
        result = extract_job_requirements(
            "Required:\nPython\n\nPreferred:\nDocker and Kubernetes"
        )

        preferred = {skill.canonical_name: skill for skill in result.preferred_skills}
        self.assertIn("Docker", preferred)
        self.assertIn("Kubernetes", preferred)
        self.assertTrue(
            all(
                skill.requirement_priority == RequirementPriority.PREFERRED
                for skill in preferred.values()
            )
        )
        self.assertTrue(
            all(skill.status == MentionStatus.CONFIRMED for skill in preferred.values())
        )

    def test_required_and_preferred_job_skills_are_separated(self) -> None:
        result = extract_job_requirements(
            "Required:\nPython\n\nPreferred:\nDocker and Kubernetes"
        )

        self.assertTrue(
            all(skill.requirement_priority == RequirementPriority.REQUIRED for skill in result.required_skills)
        )
        self.assertTrue(
            all(skill.requirement_priority == RequirementPriority.PREFERRED for skill in result.preferred_skills)
        )

if __name__ == "__main__":
    unittest.main()
