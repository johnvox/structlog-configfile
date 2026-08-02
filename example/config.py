from pathlib import Path

from structlog_configfile.utils.processors import UvicornProcessor

logging_config_file = Path(__file__).parent.joinpath("custom_logger.yaml")

logging_processors = [UvicornProcessor()]
