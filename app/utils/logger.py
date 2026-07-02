"""Centralized logger configuration

Every other module obtains its logger via get_logger() instead of calling
print() or instantiating its own handlers. Configuration happens exactly
once per process: the first call to get_logger() installs a colored
console sink and a daily-rotating file sink; subsequent calls reuse the
same configured logger instance.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import TYPE_CHECKING

from loguru import logger as _logger

if TYPE_CHECKING:
    from loguru import Logger

# Configs

_LOG_DIR = Path("logs")
_LOG_FILE = _LOG_DIR / "ingestion.log"
_ROTATION = "00:00"
_RETENTION = "14 days"

_CONSOLE_FORMAT = (
    "<green>{time:YYYY-MM-DD HH:mm:ss}</green> | "
    "<level>{level: <8}</level> | "
    "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - "
    "<level>{message}</level>"
)
_FILE_FORMAT = "{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}"

_configured = False

def _configure(console_level: str, file_level: str) -> None:
    """Install console and rotating-file sinks on the shared Loguru logger.
 
    Args:
        console_level: Minimum level emitted to the console (stderr).
        file_level: Minimum level emitted to the rotating log file.
    """
    
    global _configured

    _logger.remove()
    _logger.add(sys.stderr, 
                level=console_level,
                format=_CONSOLE_FORMAT,
                colorize=True)
    
    _LOG_DIR.mkdir(parents=True, exist_ok=True)
    _logger.add(
        _LOG_FILE,
        level=file_level,
        format=_FILE_FORMAT,
        rotation=_ROTATION,
        retention=_RETENTION,
        encoding="utf-8",
        enqueue=True,
        backtrace=False,
        diagnose=False,
    )
    _configured = True

def get_logger(console_level: str = "INFO", file_level: str = "DEBUG") -> Logger:
    """Return the shared, lazily-configured Loguru logger.
 
    Args:
        console_level: Minimum level for console output. Only applied on
            the first call in a process.
        file_level: Minimum level for the rotating file sink. Only applied
            on the first call in a process.
 
    Returns:
        The process-wide Loguru logger instance.
    """
    if not _configured:
        _configure(console_level, file_level)
    return _logger