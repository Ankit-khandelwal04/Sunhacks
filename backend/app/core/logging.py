"""
Structured logging configuration with log rotation.

Call ``setup_logging()`` once at app startup to configure the root logger
with a consistent JSON-friendly format and log rotation.
"""

from __future__ import annotations

import logging
import os
import sys
from logging.handlers import RotatingFileHandler


def setup_logging(level: int = logging.INFO) -> None:
    """
    Configure the root logger with a human-readable, timestamped format.
    
    Features:
    - Console output to stdout
    - File output with rotation (100MB max size, 5 backup files)
    - Configurable log level via LOG_LEVEL environment variable
    """
    # Get log level from environment
    log_level_str = os.getenv("LOG_LEVEL", "INFO").upper()
    log_level = getattr(logging, log_level_str, logging.INFO)
    
    fmt = (
        "%(asctime)s | %(levelname)-8s | %(name)s:%(lineno)d | %(message)s"
    )
    formatter = logging.Formatter(fmt, datefmt="%Y-%m-%d %H:%M:%S")
    
    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)
    
    # File handler with rotation (100MB max, 5 backups)
    log_dir = os.getenv("LOG_DIR", "logs")
    os.makedirs(log_dir, exist_ok=True)
    log_file = os.path.join(log_dir, "governance.log")
    
    file_handler = RotatingFileHandler(
        log_file,
        maxBytes=100 * 1024 * 1024,  # 100MB
        backupCount=5,
        encoding='utf-8'
    )
    file_handler.setFormatter(formatter)

    root = logging.getLogger()
    root.setLevel(log_level)
    
    # Prevent duplicate handlers on hot-reload
    if not root.handlers:
        root.addHandler(console_handler)
        root.addHandler(file_handler)


def get_logger(name: str) -> logging.Logger:
    """Return a child logger scoped to *name*."""
    return logging.getLogger(name)
