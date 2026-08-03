import importlib
import importlib.util
import pathlib
import sys
import types
from importlib.machinery import ModuleSpec
from types import ModuleType

import deepmerge
import structlog
import structlog.stdlib
import ujson
import yaml
from jinja2 import BaseLoader, Environment

try:
    import tomllib as toml
except ModuleNotFoundError:
    import toml
import logging.config
from collections.abc import Callable
from typing import cast

from structlog_configfile import default_config

get_logger = getLogger = structlog.get_logger
default_logger_factory = structlog.stdlib.LoggerFactory()
default_bound_logger = structlog.stdlib.BoundLogger

j2env = Environment(loader=BaseLoader(), extensions=["jinja2_getenv_extension.GetenvExtension"])


def import_module(name, file_path: pathlib.Path | None = None) -> ModuleType:
    if file_path:
        spec = cast(ModuleSpec, importlib.util.spec_from_file_location(name, file_path))
    else:
        spec = cast(ModuleSpec, importlib.util.find_spec(name))
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    cast(importlib.util.Loader, spec.loader).exec_module(module)
    return module


def _logging_dict(file_suffixes: list[str], content: str):
    match file_suffixes.pop():
        case ".j2" | ".jinja" | ".jinja2":
            content = j2env.from_string(content).render()
            return _logging_dict(file_suffixes, content=content)
        case ".yaml" | ".yml":
            return yaml.safe_load(content)
        case ".json":
            return ujson.loads(content)
        case ".toml":
            return toml.loads(content)
        case _:
            raise NotImplementedError


class Configurator:
    def __init__(self, config_file: pathlib.Path | ModuleType | None = None):
        self.config = default_config
        match config_file:
            case pathlib.Path():
                try:
                    self.config = import_module("config", config_file)
                except Exception as ex:  # noqa: BLE001
                    print(f"⚠️ Error during read of {config_file} - [{type(ex)}]{ex}", file=sys.stderr)
            case types.ModuleType():
                self.config = config_file
            case _:
                pass
        self.config.__getattr__ = self._fallackback_to_default

    def _fallackback_to_default(self, name):
        try:
            return object.__getattribute__(self.config, name)
        except AttributeError:
            return object.__getattribute__(default_config, name)

    @property
    def should_handling_stdlib(self) -> bool:
        return self.config.embeds_std_lib or False

    @property
    def pre_process_processors(self):
        return self.config.pre_process_processors + (
            self.config.stdlib_preprocessor if self.should_handling_stdlib else []
        )

    @property
    def logging_processors(self):
        return self.config.stdlib_processor if self.should_handling_stdlib else []

    @property
    def structlog_processors(self):
        return self.config.structlog_processors + (
            [structlog.stdlib.ProcessorFormatter.wrap_for_formatter] if self.should_handling_stdlib else []
        )

    @property
    def post_process_processors(self):
        return self.config.post_process_processors + (
            self.config.stdlib_postprocessor if self.should_handling_stdlib else []
        )

    @property
    def logging(self):
        return self.pre_process_processors + self.logging_processors

    @property
    def structlog(self):
        return self.pre_process_processors + self.structlog_processors

    @property
    def formatter_processor(self):
        return self.post_process_processors + [self.config.renderer]

    def setup_stdlib(self) -> "Configurator":
        configDict = _logging_dict(
            default_config.logging_config_file.suffixes,
            default_config.logging_config_file.read_text(),
        )
        if self.config.logging_config_file != default_config.logging_config_file:
            configDict = deepmerge.always_merger.merge(
                configDict,
                _logging_dict(
                    cast(pathlib.Path, self.config.logging_config_file).suffixes,
                    cast(pathlib.Path, self.config.logging_config_file).read_text(),
                ),
            )
        configDict["formatters"]["structlog"] = deepmerge.always_merger.merge(
            configDict["formatters"]["structlog"],
            {"processors": self.formatter_processor, "foreign_pre_chain": self.logging},
        )

        # Reset existing handler
        for logger in logging.root.manager.loggerDict.values():
            cast(logging.Logger, logger).handlers = []

        for lg in configDict.get("loggers", {}).values():
            lg["handlers"] = lg.get("handlers", []) + ["structlog"]
        logging.config.dictConfig(configDict)
        logging.lastResort = logging.getHandlerByName("structlog")
        return self

    def setup_structlog(
        self,
        logger_factory: Callable[..., structlog.typing.WrappedLogger] = default_logger_factory,
        wrapper_class: structlog.BoundLoggerBase = default_bound_logger,
        cache_logger_on_first_use: bool = True,
    ) -> "Configurator":
        structlog.configure(
            processors=self.structlog,
            logger_factory=logger_factory,
            wrapper_class=wrapper_class,
            cache_logger_on_first_use=cache_logger_on_first_use,
        )
        return self
