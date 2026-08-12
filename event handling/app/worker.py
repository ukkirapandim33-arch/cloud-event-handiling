import time
import logging
from datetime import datetime, timezone
from sqlalchemy.orm import Session

from app.database import SessionLocal, init_db
from app import models, redis_client

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger("worker")


def process_event(event_data: dict, db: Session):
    event_id = event_data.get("id")
    if not event_id:
        logger.warning(f"Received invalid event data without id: {event_data}")
        return

    logger.info(f"Processing event {event_id} (type: {event_data.get('type')}, source: {event_data.get('source')})...")

    # Fetch existing DB record
    db_event = db.query(models.Event).filter(models.Event.id == event_id).first()
    if not db_event:
        logger.warning(f"Event {event_id} not found in database. Creating record...")
        db_event = models.Event(
            id=event_id,
            source=event_data.get("source", "unknown"),
            type=event_data.get("type", "unknown"),
            payload=event_data.get("payload", {}),
            status="pending",
        )
        db.add(db_event)

    try:
        # Simulate processing logic
        time.sleep(0.1)  # Simulated processing work

        db_event.status = "processed"
        db_event.processed_at = datetime.now(timezone.utc)
        db.commit()
        logger.info(f"Successfully processed and updated event {event_id} in database.")
    except Exception as e:
        db.rollback()
        logger.error(f"Failed to process event {event_id}: {e}")
        db_event.status = "failed"
        db.commit()


def run_worker():
    logger.info("Starting Event Consumer Worker...")
    init_db()

    while True:
        try:
            event_data = redis_client.pop_event_from_queue(timeout=3)
            if event_data:
                db = SessionLocal()
                try:
                    process_event(event_data, db)
                finally:
                    db.close()
        except Exception as e:
            logger.error(f"Unexpected worker loop exception: {e}")
            time.sleep(2)


if __name__ == "__main__":
    run_worker()
