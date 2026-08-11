"""Logging configuration for okf-cli.

Per the multi-module logging standard, this module configures both a
console handler (always active) and an optional rotating file handler
(activated when ``log_file`` is provided).
"""

import logging
import logging.handlers
from pathlib import Path


def setup_logging(
    log_file: Path | None = None,
    level: int = logging.INFO,
) -> None:
    """Configure root logger with console and optional file output.

    Args:
        log_file: Path to the rotating log file. When ``None``, only
                  console output is configured.
        level:    Logging level (default: ``logging.INFO``).
    """
    fmt = "%(asctime)s [%(levelname)s] %(name)s: %(message)s"
    handlers: list[logging.Handler] = [logging.StreamHandler()]

    if log_file is not None:
        log_file.parent.mkdir(parents=True, exist_ok=True)
        handlers.append(
            logging.handlers.RotatingFileHandler(
                log_file,
                maxBytes=1_000_000,
                backupCount=3,
                encoding="utf-8",
            )
        )

    logging.basicConfig(level=level, handlers=handlers, format=fmt)
