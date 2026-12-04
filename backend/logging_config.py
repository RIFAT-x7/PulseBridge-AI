"""Service JSON logs. Request bodies, headers and query strings stay out of logs."""
import json
import logging
from datetime import datetime, timezone


class JsonLog(logging.Formatter):
    def format(self, record):
        entry = {
            "time": datetime.fromtimestamp(record.created,timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        if record.exc_info and record.exc_info[0]:
            entry["error"] = record.exc_info[0].__name__
        return json.dumps(entry, ensure_ascii=True)


CONFIG = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {"json": {"()": "backend.logging_config.JsonLog"}},
    "handlers": {"stderr": {"class":"logging.StreamHandler","formatter":"json"}},
    "root": {"handlers":["stderr"],"level":"INFO"},
    "loggers": {"uvicorn":{"handlers":[],"propagate":True},
                "uvicorn.error":{"handlers":[],"propagate":True},
                "httpx":{"handlers":[],"level":"WARNING","propagate":True}},
}
