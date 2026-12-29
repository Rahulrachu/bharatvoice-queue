"""Structured JSON logging to stderr (12-factor friendly)."""
import json, logging, sys, time


class JsonFormatter(logging.Formatter):
    def format(self, record):
        payload = {"ts": int(time.time()), "level": record.levelname,
                   "logger": record.name, "msg": record.getMessage()}
        for key in ("token", "action", "path", "status"):
            if hasattr(record, key):
                payload[key] = getattr(record, key)
        return json.dumps(payload, ensure_ascii=False)


def get_logger(name="bharatvoice"):
    logger = logging.getLogger(name)
    if not logger.handlers:
        handler = logging.StreamHandler(sys.stderr)
        handler.setFormatter(JsonFormatter())
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
        logger.propagate = False
    return logger
