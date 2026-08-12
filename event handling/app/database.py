import time
import logging
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from app.config import settings

logger = logging.getLogger(__name__)

Base = declarative_base()

def _create_db_engine():
    try:
        eng = create_engine(settings.database_url, pool_pre_ping=True)
        # Quick test connection
        with eng.connect() as conn:
            pass
        logger.info(f"Connected to PostgreSQL database at {settings.POSTGRES_HOST}")
        return eng
    except Exception as e:
        logger.warning(f"PostgreSQL connection failed ({e}). Falling back to local SQLite database (sqlite:///./events.db)...")
        return create_engine(
            "sqlite:///./events.db",
            connect_args={"check_same_thread": False},
            pool_pre_ping=True
        )

engine = _create_db_engine()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db(retries=3, delay=1):
    """Initializes tables in database."""
    Base.metadata.create_all(bind=engine)
    logger.info("Database tables created / verified successfully.")

