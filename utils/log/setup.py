import json
import logging
import os
from typing import Sequence, Callable

from opentelemetry._logs import set_logger_provider
from opentelemetry.sdk._logs import ReadableLogRecord, LoggerProvider, LoggingHandler
from opentelemetry.sdk._logs._internal.export import ConsoleLogRecordExporter, BatchLogRecordProcessor
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.trace import set_tracer_provider

from utils.misc.settings import settings

SERVICE_NAME = "AIPack"
SERVICE_VERSION = "1.0.0"
ENVIRONMENT = settings.aipack_conf_name


def custom_formatter(record: ReadableLogRecord) -> str:
    json_str = record.to_json(None)
    json_obj = json.loads(json_str)

    def flatten_dict(obj: dict, payload: dict) -> None:
        for k, v in obj.items():
            if isinstance(v, dict):
                flatten_dict(v, payload)
            else:
                payload[k] = v

    payload = {}
    flatten_dict(json_obj, payload)

    return json.dumps(payload) + os.linesep


class FileLogRecordExporter(ConsoleLogRecordExporter):
    def __init__(self,
                 log_file_path: str,
                 formatter: Callable[
                     [ReadableLogRecord], str
                 ] = lambda record: record.to_json() + os.linesep):
        self.log_file_path = log_file_path
        self.io = open(self.log_file_path, "w")
        super().__init__(out=self.io, formatter=formatter)

    def export(self, batch: Sequence[ReadableLogRecord]):
        return super().export(batch)

    def shutdown(self):
        super().shutdown()
        self.io.close()


def setup_logger() -> None:
    # 1. Resource
    resource = Resource.create({
        "service.name": SERVICE_NAME,
        "service.version": SERVICE_VERSION,
        "deployment.environment": ENVIRONMENT,
    })

    # 2. log exporter
    console_log_exporter = ConsoleLogRecordExporter(
        formatter=custom_formatter
    )
    file_log_exporter = FileLogRecordExporter(
        log_file_path="payment-service.log",
        formatter=custom_formatter,
    )

    # 3. log processor
    console_log_processor = BatchLogRecordProcessor(
        exporter=console_log_exporter,
    )
    file_log_processor = BatchLogRecordProcessor(
        exporter=file_log_exporter,
    )

    # 4. logger provider
    logger_provider = LoggerProvider(
        resource=resource,
    )
    logger_provider.add_log_record_processor(console_log_processor)
    logger_provider.add_log_record_processor(file_log_processor)
    set_logger_provider(logger_provider)

    # 5. log handler
    custom_log_handler = LoggingHandler(
        level=logging.DEBUG,
        logger_provider=logger_provider,
    )

    # 6. bind to logging
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.DEBUG)
    root_logger.addHandler(custom_log_handler)


def setup_tracer() -> None:
    # 1. Resource
    resource = Resource.create({
        "service.name": SERVICE_NAME,
        "service.version": SERVICE_VERSION,
        "deployment.environment": ENVIRONMENT,
    })

    # 2. trace provider
    custom_tracer_provider = TracerProvider(
        resource=resource,
    )
    set_tracer_provider(custom_tracer_provider)
