import structlog

from structlog_configfile import default_config, get_logger
from structlog_configfile.configurator import Configurator


def test_configurator_get_logger():
    get_logger()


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
