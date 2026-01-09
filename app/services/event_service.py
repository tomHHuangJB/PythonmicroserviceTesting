import logging


logger = logging.getLogger(__name__)


def publish_event(event_type: str, payload: dict) -> None:
    # Simulate publishing an event to an external system.
    logger.info("event_published type=%s payload=%s", event_type, payload)
