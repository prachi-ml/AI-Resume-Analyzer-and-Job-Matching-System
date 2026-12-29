import unittest

from resume_analyzer.domain.extraction import (
    MatchStatus,
    RequirementPriority,
)
from resume_analyzer.services.extraction import (
    compare_resume_to_job,
    extract_job_requirements,
    extract_resume,
)
from resume_analyzer.services.matching import calculate_baseline_match


class BaselineMatchingTests(unittest.TestCase):
    def test_exact_skill_matches_and_aliases(self) -> None:
        resume = extract_resume("Synthetic project using Python and sklearn.")
        job = extract_job_requirements(
            "Required:\nPython and scikit-learn\n\nPreferred:\nDocker"
        )
        evidence = compare_resume_to_job(resume, job)
        result = calculate_baseline_match(resume, job.text, evidence)

        matched_names = {item.skill.canonical_name for item in result.matched_skills}
        self.assertIn("Python", matched_names)
        self.assertIn("scikit-learn", matched_names)
        self.assertEqual(result.matched_required_count, 2)
        self.assertEqual(result.required_skill_coverage, 1.0)

    def test_missing_and_preferred_skills_are_missing_not_uncertain(self) -> None:
        resume = extract_resume("Python portfolio.")
        job = extract_job_requirements(
            "Required:\nPython and SQL\n\nPreferred:\nDocker"
        )
        evidence = compare_resume_to_job(resume, job)
        result = calculate_baseline_match(resume, job.text, evidence)

        missing_names = {item.skill.canonical_name for item in result.missing_skills}
        uncertain_names = {item.skill.canonical_name for item in result.uncertain_skills}
        self.assertIn("SQL", missing_names)
        self.assertIn("Docker", missing_names)
        self.assertNotIn("Docker", uncertain_names)
        docker = next(
            item for item in result.missing_skills if item.skill.canonical_name == "Docker"
        )
        self.assertEqual(docker.match_status, MatchStatus.MISSING)
        self.assertEqual(docker.requirement_priority, RequirementPriority.PREFERRED)

    def test_negated_resume_skill_is_uncertain(self) -> None:
        resume = extract_resume("Python portfolio. No experience with Docker.")
        job = extract_job_requirements("Required:\nPython and Docker")
        evidence = compare_resume_to_job(resume, job)
        result = calculate_baseline_match(resume, job.text, evidence)

        uncertain_names = {
            item.skill.canonical_name for item in result.uncertain_skills
        }
        self.assertIn("Docker", uncertain_names)
        docker = next(
            item for item in result.uncertain_skills
            if item.skill.canonical_name == "Docker"
        )
        self.assertEqual(docker.match_status, MatchStatus.UNCERTAIN)

    def test_empty_inputs_have_zero_scores(self) -> None:
        resume = extract_resume("")
        job = extract_job_requirements("")
        evidence = compare_resume_to_job(resume, job)
        result = calculate_baseline_match(resume, job.text, evidence)

        self.assertEqual(result.skill_coverage, 0.0)
        self.assertEqual(result.text_similarity, 0.0)
        self.assertEqual(result.overall_score, 0.0)

    def test_no_overlap_has_zero_text_similarity_and_bounds_scores(self) -> None:
        resume = extract_resume("Python")
        job = extract_job_requirements("Required:\nKubernetes")
        evidence = compare_resume_to_job(resume, job)
        result = calculate_baseline_match(resume, job.text, evidence)

        self.assertEqual(result.text_similarity, 0.0)
        for name in (
            "skill_coverage",
            "required_skill_coverage",
            "preferred_skill_coverage",
            "text_similarity",
            "overall_score",
        ):
            value = getattr(result, name)
            self.assertGreaterEqual(value, 0.0)
            self.assertLessEqual(value, 1.0)

    def test_score_breakdown_is_transparent_and_advisory(self) -> None:
        resume = extract_resume("Python")
        job = extract_job_requirements(
            "Required:\nPython and SQL\n\nPreferred:\nDocker"
        )
        evidence = compare_resume_to_job(resume, job)
        result = calculate_baseline_match(resume, job.text, evidence)

        names = {component.name for component in result.score_breakdown}
        self.assertEqual(
            names,
            {"required_skill_coverage", "preferred_skill_coverage", "text_similarity"},
        )
        self.assertTrue(all(component.explanation for component in result.score_breakdown))
        self.assertIn("must not", result.advisory_disclaimer)
        self.assertIn("probability", result.advisory_disclaimer)

    def test_preferred_match_is_matched_not_uncertain(self) -> None:
        resume = extract_resume("Docker portfolio.")
        job = extract_job_requirements("Preferred:\nDocker")
        evidence = compare_resume_to_job(resume, job)
        result = calculate_baseline_match(resume, job.text, evidence)

        docker_matches = [
            item for item in result.matched_skills
            if item.skill.canonical_name == "Docker"
        ]
        self.assertEqual(len(docker_matches), 1)
        self.assertEqual(docker_matches[0].match_status, MatchStatus.MATCHED)
        self.assertEqual(
            docker_matches[0].requirement_priority,
            RequirementPriority.PREFERRED,
        )
        self.assertEqual(result.uncertain_skills, ())


if __name__ == "__main__":
    unittest.main()
