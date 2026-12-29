"""Application logging configuration."""

import logging

from resume_analyzer.config import Settings, get_settings


def configure_logging(settings: Settings | None = None) -> None:
    """Configure root logging without emitting configuration values."""
    active_settings = settings or get_settings()
    root_logger = logging.getLogger()
    root_logger.setLevel(active_settings.log_level)

    if root_logger.handlers:
        return

    handler = logging.StreamHandler()
    handler.setFormatter(
        logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s")
    )
    root_logger.addHandler(handler)
