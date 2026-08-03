import pathlib
from contextlib import contextmanager
from unittest.mock import MagicMock, call

import structlog

import structlog_configfile
from structlog_configfile import default_config, get_logger
from structlog_configfile.configurator import Configurator


@contextmanager
def magick_context(*mocks: MagicMock):
    yield
    for mock in mocks:
        mock.reset_mock()


def test_configurator_get_logger():
    get_logger()


def test_get_logger_passed_args(monkeypatch):
    struct_logger_mock = MagicMock()
    configurator_logger_mock = MagicMock()
    monkeypatch.setattr(structlog_configfile, "_get_logger", struct_logger_mock)
    monkeypatch.setattr(structlog_configfile, "Configurator", configurator_logger_mock)

    with magick_context(struct_logger_mock, configurator_logger_mock):
        get_logger()
        struct_logger_mock.assert_called_once()
        configurator_logger_mock.assert_called_once()
        configurator_logger_mock.assert_has_calls(
            [
                call(None),
                call().setup_stdlib(),
                call().setup_stdlib().setup_structlog(),
            ]
        )

    with magick_context(struct_logger_mock, configurator_logger_mock):
        get_logger(y=1)
        struct_logger_mock.assert_called_once_with(y=1)
        configurator_logger_mock.assert_called_once()
        configurator_logger_mock.assert_has_calls(
            [
                call(None),
                call().setup_stdlib(),
                call().setup_stdlib().setup_structlog(),
            ]
        )

    with magick_context(struct_logger_mock, configurator_logger_mock):
        get_logger(config_file=pathlib.Path("."))
        struct_logger_mock.assert_called_once()
        configurator_logger_mock.assert_called_once()
        configurator_logger_mock.assert_has_calls(
            [
                call(pathlib.Path(".")),
                call().setup_stdlib(),
                call().setup_stdlib().setup_structlog(),
            ]
        )

    with magick_context(struct_logger_mock, configurator_logger_mock):
        get_logger("j", config_file=pathlib.Path("."))
        struct_logger_mock.assert_called_once_with("j")
        configurator_logger_mock.assert_called_once()
        configurator_logger_mock.assert_has_calls(
            [
                call(pathlib.Path(".")),
                call().setup_stdlib(),
                call().setup_stdlib().setup_structlog(),
            ]
        )

    with magick_context(struct_logger_mock, configurator_logger_mock):
        get_logger(k="j", config_file=pathlib.Path("."))
        struct_logger_mock.assert_called_once_with(k="j")
        configurator_logger_mock.assert_called_once()
        configurator_logger_mock.assert_has_calls(
            [
                call(pathlib.Path(".")),
                call().setup_stdlib(),
                call().setup_stdlib().setup_structlog(),
            ]
        )

    with magick_context(struct_logger_mock, configurator_logger_mock):
        get_logger(k="j", config_file=pathlib.Path("."), logger_factory="h")
        struct_logger_mock.assert_called_once_with(k="j")
        configurator_logger_mock.assert_called_once()
        configurator_logger_mock.assert_has_calls(
            [
                call(pathlib.Path(".")),
                call().setup_stdlib(),
                call().setup_stdlib().setup_structlog(logger_factory="h"),
            ]
        )

    with magick_context(struct_logger_mock, configurator_logger_mock):
        get_logger("j", config_file=pathlib.Path("."), logger_factory="h")
        struct_logger_mock.assert_called_once_with("j")
        configurator_logger_mock.assert_called_once()
        configurator_logger_mock.assert_has_calls(
            [
                call(pathlib.Path(".")),
                call().setup_stdlib(),
                call().setup_stdlib().setup_structlog(logger_factory="h"),
            ]
        )


def test_configurator_uses_defaults_when_no_config_is_provided():
    configurator = Configurator()

    assert configurator.should_handling_stdlib == default_config.embeds_std_lib
    assert configurator.structlog_processors == default_config.structlog_processors + [
        structlog.stdlib.ProcessorFormatter.wrap_for_formatter
    ]
    assert configurator.logging_processors == default_config.stdlib_processor

    assert (
        configurator.pre_process_processors
        == default_config.pre_process_processors + default_config.stdlib_preprocessor
    )
    assert (
        configurator.post_process_processors
        == default_config.post_process_processors + default_config.stdlib_postprocessor
    )

    assert configurator.logging == configurator.pre_process_processors + configurator.logging_processors
    assert configurator.structlog == configurator.pre_process_processors + configurator.structlog_processors

    assert configurator.formatter_processor == configurator.post_process_processors + [default_config.renderer]


def test_configurator_loads_bad_custom_configuration_module(resource_path_root, capsys):
    module_path = resource_path_root / "custom_config.fake.py"

    _ = Configurator(module_path)
    assert capsys.readouterr().err != ""


def test_configurator_loads_custom_configuration_module_file(resource_path_root, capsys):
    module_path = resource_path_root / "custom_config.py"

    configurator = Configurator(module_path)
    assert capsys.readouterr().err == ""
    assert configurator.config.logging_config_file == resource_path_root / "custom_logging.yaml"
    assert configurator.structlog_processors == ["custom"]
    assert configurator.post_process_processors == ["post"]
    assert configurator.should_handling_stdlib is False


def test_configurator_loads_custom_configuration_module(resource_path_root, capsys):
    import tests.testresources.custom_config

    configurator = Configurator(tests.testresources.custom_config)

    assert capsys.readouterr().err == ""
    assert configurator.config.logging_config_file == resource_path_root / "custom_logging.yaml"
    assert configurator.structlog_processors == ["custom"]
    assert configurator.post_process_processors == ["post"]
    assert configurator.should_handling_stdlib is False


# def test_get_logger_returns_a_structlog_logger():
#     logger = get_logger()

#     assert logger is not None
#     logger.info("hello", user="alice")
