import logging
import os
import unittest
from unittest.mock import patch

from pydantic import SecretStr, ValidationError

from resume_analyzer.config import Settings
from resume_analyzer.logging_config import configure_logging


class SettingsTests(unittest.TestCase):
    def test_defaults_work_without_environment_or_database_configuration(self) -> None:
        with patch.dict(os.environ, {}, clear=True):
            settings = Settings(_env_file=None)

        self.assertEqual(settings.environment, "development")
        self.assertEqual(settings.log_level, "INFO")
        self.assertIsNone(settings.database_url)
        self.assertEqual(str(settings.ollama_base_url), "http://localhost:11434/")
        self.assertEqual(settings.ollama_model, "qwen2.5:7b")
        self.assertEqual(settings.max_upload_size_bytes, 10 * 1024 * 1024)
        self.assertEqual(settings.max_job_description_chars, 50_000)

    def test_environment_variables_override_defaults(self) -> None:
        with patch.dict(
            os.environ,
            {
                "RESUME_ANALYZER_ENVIRONMENT": "testing",
                "RESUME_ANALYZER_LOG_LEVEL": "DEBUG",
                "RESUME_ANALYZER_MAX_UPLOAD_SIZE_BYTES": "2048",
            },
            clear=True,
        ):
            settings = Settings(_env_file=None)

        self.assertEqual(settings.environment, "testing")
        self.assertEqual(settings.log_level, "DEBUG")
        self.assertEqual(settings.max_upload_size_bytes, 2048)

    def test_invalid_settings_are_rejected(self) -> None:
        with self.assertRaises(ValidationError):
            Settings(log_level="TRACE", _env_file=None)

        with self.assertRaises(ValidationError):
            Settings(max_upload_size_bytes=0, _env_file=None)

        with self.assertRaises(ValidationError):
            Settings(database_url="not-a-postgresql-url", _env_file=None)

        with self.assertRaises(ValidationError):
            Settings(ollama_base_url="not-an-http-url", _env_file=None)

        with self.assertRaises(ValidationError):
            Settings(ollama_model="", _env_file=None)

    def test_optional_database_url_is_not_required(self) -> None:
        settings = Settings(database_url=None, _env_file=None)

        self.assertIsNone(settings.database_url)

    def test_database_url_is_validated_and_redacted(self) -> None:
        settings = Settings(
            database_url=(
                "postgresql+psycopg://resume_analyzer:private-password"
                "@localhost:5432/resume_analyzer"
            ),
            _env_file=None,
        )

        self.assertIsInstance(settings.database_url, SecretStr)
        self.assertNotIn("private-password", repr(settings))
        self.assertEqual(str(settings.database_url), "**********")

    def test_configured_logging_does_not_expose_secret_values(self) -> None:
        settings = Settings(
            database_url=(
                "postgresql+psycopg://resume_analyzer:private-password"
                "@localhost:5432/resume_analyzer"
            ),
            log_level="DEBUG",
            _env_file=None,
        )
        root_logger = logging.getLogger()
        original_level = root_logger.level
        try:
            configure_logging(settings)
            self.assertEqual(root_logger.level, logging.DEBUG)

            with self.assertLogs("resume_analyzer", level="INFO") as captured:
                logging.getLogger("resume_analyzer").info(
                    "Database configuration: %s", settings.database_url
                )
        finally:
            root_logger.setLevel(original_level)

        output = "\n".join(captured.output)
        self.assertNotIn("private-password", output)
        self.assertIn("**********", output)


if __name__ == "__main__":
    unittest.main()
