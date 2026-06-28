from loguru import logger

from config import get_settings

settings = get_settings()

LOG_FORMAT = (
    "<green>{time:YYYY-MM-DD HH:mm:ss}</green> | "
    "<level>{level: <8}</level> | "
    "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> | "
    "<level>{message}</level>"
)

# Remove default logger
logger.remove()

# Console Logger
logger.add(
    sink=lambda msg: print(msg, end=""),
    level=settings.log_level,
    format=LOG_FORMAT,
    colorize=True,
)

# File Logger
logger.add(
    settings.log_file_path,
    level=settings.log_level,
    format=LOG_FORMAT,
    rotation="5 MB",
    retention="10 days",
    compression="zip",
    enqueue=True,
    encoding="utf-8",
)

__all__ = ["logger"]
