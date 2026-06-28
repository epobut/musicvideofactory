import logging
import sys

LOGGER_NAME = "MusicVideoFactory"

logger = logging.getLogger(LOGGER_NAME)

if not logger.handlers:

    logger.setLevel(logging.INFO)

    handler = logging.StreamHandler(sys.stdout)

    formatter = logging.Formatter(
        "[%(levelname)s] %(message)s"
    )

    handler.setFormatter(formatter)

    logger.addHandler(handler)


def success(message: str):
    logger.info(f"✔ {message}")


def info(message: str):
    logger.info(message)


def warning(message: str):
    logger.warning(message)


def error(message: str):
    logger.error(message)