from pathlib import Path

import structlog
from structlog.processors import CallsiteParameter
from structlog.typing import Processor

from structlog_configfile.utils.processors import KeyFilterProcessor, ValueFilterProcessor

"""
    This processors applies to ALL logs, the one from structlog as well as logging
"""
logging_config_file = Path(__file__).parent.joinpath("default.logging.yaml.j2")

embeds_std_lib = True

# What to do with logs before processing
pre_process_processors: list[Processor] = [
    structlog.processors.TimeStamper(fmt="iso"),
]

# What to do with logs produced by structlog
structlog_processors: list[Processor] = []

# What to do with logs produced by stdlib
logging_processors: list[Processor] = [structlog.processors.EventRenamer("msg")]

# What to do after all log processing
post_process_processors: list[Processor] = []

# How log will look like
renderer: (
    structlog.processors.JSONRenderer | structlog.processors.LogfmtRenderer | structlog.processors.KeyValueRenderer
) = structlog.processors.JSONRenderer()


stdlib_preprocessor: list[Processor] = [
    structlog.contextvars.merge_contextvars,
    structlog.stdlib.add_log_level,
    structlog.stdlib.add_logger_name,
    structlog.processors.dict_tracebacks,
    structlog.processors.StackInfoRenderer(),
    structlog.processors.CallsiteParameterAdder(
        parameters=[
            CallsiteParameter.FILENAME,
            CallsiteParameter.FUNC_NAME,
            CallsiteParameter.LINENO,
        ]
    ),
]

stdlib_processor: list[Processor] = [
    structlog.stdlib.filter_by_level,
    structlog.stdlib.ProcessorFormatter.wrap_for_formatter,
    structlog.processors.EventRenamer("msg"),
]

stdlib_postprocessor: list[Processor] = [
    structlog.stdlib.ProcessorFormatter.remove_processors_meta,
    KeyFilterProcessor("positional_args", "color_message"),
    ValueFilterProcessor(None),
]
