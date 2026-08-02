from pathlib import Path

import structlog

logging_config_file = Path(__file__).parent.joinpath("custom_logging.yaml")

pre_process_processors = [structlog.processors.TimeStamper(fmt="iso")]

structlog_processors = ["custom"]

post_process_processors = ["post"]

renderer = structlog.processors.JSONRenderer()

embeds_std_lib = False
