import json
import logging
import sys
from threading import Lock
from logging.handlers import RotatingFileHandler
from pathlib import Path
from datetime import datetime, timezone
from typing import Any
from opentelemetry.trace import get_current_span
from utils.misc.settings import settings

SERVICE_NAME = "AIPack"
SERVICE_VERSION = "1.0.0"
ENVIRONMENT = settings.meta.environment
MAX_LOG_FILE_SIZE_BYTES = 500 * 1024 * 1024
LOG_FILE_NAME_PREFIX = "aipack"
LOG_FILE_DATE_FORMAT = "%Y-%m-%d"
DEFAULT_LOG_RECORD_FIELDS = set(logging.makeLogRecord({}).__dict__.keys()) | {"message", "asctime"}
_LOGGING_CONFIGURED = False
_LOGGING_LOCK = Lock()


def _to_json_safe(value: Any) -> Any:
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, dict):
        return {str(k): _to_json_safe(v) for k, v in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [_to_json_safe(v) for v in value]
    return str(value)


def _extract_extra_fields(record: logging.LogRecord) -> dict[str, Any]:
    extra_fields: dict[str, Any] = {}

    fields = getattr(record, "fields", None)
    if isinstance(fields, dict):
        extra_fields.update(fields)

    for key, value in record.__dict__.items():
        if key in DEFAULT_LOG_RECORD_FIELDS or key == "fields" or key.startswith("_"):
            continue
        extra_fields[key] = value

    return {key: _to_json_safe(value) for key, value in extra_fields.items()}


class FlatOtelJsonFormatter(logging.Formatter):
    def __init__(self, service_name: str, service_version: str, environment: str):
        super().__init__()
        self.service_name = service_name
        self.service_version = service_version
        self.environment = environment

    def format(self, record: logging.LogRecord) -> str:
        now = datetime.now(timezone.utc).isoformat()

        payload: dict[str, Any] = {
            "timestamp": now,
            "observed_timestamp": now,
            "severity_text": record.levelname,
            "severity_number": record.levelno,
            "body": record.getMessage(),
            "service_name": self.service_name,
            "service_version": self.service_version,
            "deployment_environment": self.environment,
            "logger_name": record.name,
            "code_file": record.filename,
            "code_line": record.lineno,
        }

        # Add trace context if present
        span = get_current_span()
        span_ctx = span.get_span_context() if span is not None else None
        if span_ctx and span_ctx.is_valid:
            payload["trace_id"] = format(span_ctx.trace_id, "032x")
            payload["span_id"] = format(span_ctx.span_id, "016x")
            payload["trace_flags"] = int(span_ctx.trace_flags)

        payload.update(_extract_extra_fields(record))

        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)

        return json.dumps(payload, ensure_ascii=False)


class DateAwareRotatingFileHandler(RotatingFileHandler):
    def __init__(
            self,
            log_root: str,
            filename_prefix: str,
            max_bytes: int,
            backup_count: int = 100,
            encoding: str = "utf-8",
    ):
        self.log_root = Path(log_root).expanduser()
        self.log_root.mkdir(parents=True, exist_ok=True)
        self.filename_prefix = filename_prefix
        self.current_date = self._get_current_date()
        super().__init__(
            filename=str(self._build_log_file_path(self.current_date)),
            maxBytes=max_bytes,
            backupCount=backup_count,
            encoding=encoding,
        )

    def _get_current_date(self) -> str:
        return datetime.now().strftime(LOG_FILE_DATE_FORMAT)

    def _build_log_file_path(self, current_date: str) -> Path:
        return self.log_root / f"{self.filename_prefix}-{current_date}.log"

    def _refresh_log_file_path(self) -> None:
        latest_date = self._get_current_date()
        if latest_date == self.current_date:
            return

        self.current_date = latest_date
        if self.stream:
            self.stream.close()
            self.stream = None

        self.baseFilename = str(self._build_log_file_path(latest_date))
        if not self.delay:
            self.stream = self._open()

    def emit(self, record: logging.LogRecord) -> None:
        self._refresh_log_file_path()
        super().emit(record)


def build_log_file_path() -> Path:
    log_root = Path(settings.paths.log_root).expanduser()
    log_root.mkdir(parents=True, exist_ok=True)
    current_date = datetime.now().strftime(LOG_FILE_DATE_FORMAT)
    return log_root / f"{LOG_FILE_NAME_PREFIX}-{current_date}.log"


def reset_root_logger(root_logger: logging.Logger) -> None:
    for handler in root_logger.handlers[:]:
        root_logger.removeHandler(handler)
        handler.close()


def configure_logging(
        level: int = logging.INFO,
        force: bool = False,
) -> None:
    global _LOGGING_CONFIGURED

    with _LOGGING_LOCK:
        if _LOGGING_CONFIGURED and not force:
            return

        log_file_path = build_log_file_path()

        root_logger = logging.getLogger()
        root_logger.setLevel(level)
        reset_root_logger(root_logger)

        flat_formatter = FlatOtelJsonFormatter(
            service_name=SERVICE_NAME,
            service_version=SERVICE_VERSION,
            environment=ENVIRONMENT,
        )

        # Console output: flat JSON too, if you want consistency
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(level)
        console_handler.setFormatter(flat_formatter)
        root_logger.addHandler(console_handler)

        # File output: this is what Fluent Bit tails
        if log_file_path is not None and settings.paths.log_root.strip() != "":
            file_handler = DateAwareRotatingFileHandler(
                log_root=settings.paths.log_root,
                filename_prefix=LOG_FILE_NAME_PREFIX,
                max_bytes=MAX_LOG_FILE_SIZE_BYTES,
            )
            file_handler.setLevel(level)
            file_handler.setFormatter(flat_formatter)
            root_logger.addHandler(file_handler)

        _LOGGING_CONFIGURED = True

class LogHelper:
    @classmethod
    def configure(cls, level: int = logging.INFO, force: bool = False) -> None:
        configure_logging(level=level, force=force)

    @classmethod
    def get_logger(cls, name: str | None = None) -> logging.Logger:
        return logging.getLogger(name)

LogHelper.configure()
