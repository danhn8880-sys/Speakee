"""
Logger module - Cấu hình loguru với multiple sinks.
- app.log: Tất cả logs (debug, error, exception)
- exception.log: Chỉ exception logs
"""

import sys
from pathlib import Path
from loguru import logger as _loguru_logger

from settings import BASE_DIR

# ============== Module-level initialization ==============
LOG_DIR = Path(BASE_DIR) / "logs"
LOG_DIR.mkdir(exist_ok=True)

# Remove default handler
_loguru_logger.remove()

# 1. Console handler - hiển thị tất cả logs
_loguru_logger.add(
    sys.stderr,
    format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>",
    level="DEBUG",
)

# 2. App log file - tất cả logs (debug, info, warning, error, exception)
_loguru_logger.add(
    LOG_DIR / "app.log",
    format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}",
    level="DEBUG",
    rotation="10 MB",
    retention="7 days",
    compression="zip",
    encoding="utf-8",
)

# 3. Exception log file - chỉ ERROR và CRITICAL
_loguru_logger.add(
    LOG_DIR / "exception.log",
    format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}\n{exception}",
    level="ERROR",
    rotation="10 MB",
    retention="30 days",
    compression="zip",
    encoding="utf-8",
    backtrace=True,
    diagnose=True,
)


# ============== Logger Class ==============
class Logger:
    """
    Logger class với class methods.

    Sử dụng:
        from module.utils.logger import Logger

        Logger.debug("Debug message")
        Logger.error("Error message")
        Logger.exception("Exception with traceback")
    """

    _logger = _loguru_logger

    @classmethod
    def debug(cls, message: str):
        """Log debug message -> app.log + console"""
        cls._logger.debug(message)

    @classmethod
    def info(cls, message: str):
        """Log info message -> app.log + console"""
        cls._logger.info(message)

    @classmethod
    def warning(cls, message: str):
        """Log warning message -> app.log + console"""
        cls._logger.warning(message)

    @classmethod
    def error(cls, message: str):
        """Log error message -> app.log + exception.log + console"""
        cls._logger.error(message)

    @classmethod
    def exception(cls, message: str, *args, **kwargs):
        """Log exception with traceback -> app.log + exception.log + console"""
        cls._logger.exception(message)

    @classmethod
    def critical(cls, message: str):
        """Log critical message -> app.log + exception.log + console"""
        cls._logger.critical(message)


# Export
__all__ = ["Logger"]
