"""Logging setup using loguru — single sink for stdout + rotating file."""
import sys

from loguru import logger

import config

logger.remove()
logger.add(sys.stdout, level="INFO", format="<green>{time:HH:mm:ss}</green> | <level>{level: <7}</level> | {message}")
logger.add(
    config.LOG_FILE,
    rotation="5 MB",
    retention=3,
    level="INFO",
    format="{time:YYYY-MM-DD HH:mm:ss} | {level: <7} | {message}",
)

log = logger
