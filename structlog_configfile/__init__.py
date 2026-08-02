import importlib.metadata
import os
import pathlib
from types import ModuleType

from structlog import get_logger as _get_logger

from structlog_configfile.configurator import Configurator

try:
    __version__ = importlib.metadata.version(__name__)
except importlib.metadata.PackageNotFoundError:
    __version__ = "0.0.0"  # Fallback for development mode

STRUCTLOG_CONFIG_FILE = pathlib.Path(os.getenv("STRUCTLOG_CONFIG_FILE", ""))


def get_logger(config_file: pathlib.Path | ModuleType = STRUCTLOG_CONFIG_FILE, *args, **kwargs):
    Configurator(config_file).setup_stdlib().setup_structlog()
    return _get_logger(*args, **kwargs)


getLoger = get_logger
__all__ = ["getLoger", "get_logger"]
