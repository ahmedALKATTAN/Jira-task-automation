
import json
import logging
import time
import uuid


logger = logging.getLogger("ai_smart_task")
logger.setLevel(logging.INFO)

if not logger.handlers:
    handler = logging.StreamHandler()
    handler.setFormatter(
        logging.Formatter("%(message)s")
    )
    logger.addHandler(handler)


def record_event(
    event: str,
    *,
    request_id: str | None = None,
    **fields,
):
    """Write a structured JSON log event."""

    payload = {
        "event": event,
        "request_id": request_id,
        "timestamp": time.time(),
        **fields,
    }

    logger.info(json.dumps(payload))


def new_request_id():
    return str(uuid.uuid4())
