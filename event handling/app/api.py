import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends, HTTPException, status
from sqlalchemy.orm import Session
import redis

from app.config import settings
from app.database import get_db, init_db, engine
from app import models, schemas, redis_client

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger("api")


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Initializing database schema on startup...")
    init_db()
    yield
    logger.info("Shutting down API service.")


app = FastAPI(
    title="Cloud-Based Event Handling System",
    description="API for ingesting and monitoring cloud events",
    version="1.0.0",
    lifespan=lifespan,
)


@app.post("/events", response_model=schemas.EventResponse, status_code=status.HTTP_201_CREATED)
def create_event(event_in: schemas.EventCreate, db: Session = Depends(get_db)):
    """Ingests a new event, stores it in PostgreSQL with status 'pending', and pushes it to Redis queue."""
    effective_payload = event_in.get_effective_payload()

    db_event = models.Event(
        source=event_in.source,
        type=event_in.type,
        payload=effective_payload,
        status="pending",
    )
    db.add(db_event)
    db.commit()
    db.refresh(db_event)

    queue_payload = db_event.to_dict()
    try:
        redis_client.publish_event_to_queue(queue_payload)
    except Exception as e:
        logger.error(f"Failed to push event {db_event.id} to Redis queue: {e}")
        # Keep status pending; worker or retry mechanism can recover
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Event stored in database but failed to publish to message queue: {str(e)}",
        )

    return db_event


@app.get("/events/{event_id}", response_model=schemas.EventResponse)
def get_event(event_id: str, db: Session = Depends(get_db)):
    """Retrieves single event status and data by ID."""
    db_event = db.query(models.Event).filter(models.Event.id == event_id).first()
    if not db_event:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found")
    return db_event


@app.get("/health", response_model=schemas.HealthCheckResponse)
def health_check():
    """Checks connections to PostgreSQL and Redis."""
    postgres_status = "ok"
    redis_status = "ok"

    # Check PostgreSQL
    try:
        from sqlalchemy import text
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
    except Exception as e:
        postgres_status = f"unhealthy: {str(e)}"

    # Check Redis
    try:
        r = redis_client.get_redis_client()
        r.ping()
    except Exception as e:
        redis_status = f"unhealthy: {str(e)}"

    overall_status = "healthy" if (postgres_status == "ok" and redis_status == "ok") else "unhealthy"

    return schemas.HealthCheckResponse(
        status=overall_status,
        postgres=postgres_status,
        redis=redis_status,
    )
