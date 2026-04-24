from collections.abc import Generator

from redis import Redis
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import settings

engine = create_engine(settings.database_url, future=True, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)
redis_client = Redis.from_url(settings.redis_url, decode_responses=True)


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def initialize_database() -> None:
    from app.db import models  # noqa: F401
    from app.db.bootstrap import seed_reference_data

    try:
        with SessionLocal() as db:
            seed_reference_data(db)
    except Exception:
        # Migrations may not have run yet; seeding is best-effort at startup.
        return


def get_redis() -> Redis:
    return redis_client
