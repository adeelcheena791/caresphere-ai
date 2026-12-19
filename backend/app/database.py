from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, sessionmaker
from .config import settings

if settings.database_url.startswith("sqlite"):
    _options = {"connect_args": {"check_same_thread": False}}
else:
    _options = {"pool_size": settings.db_pool_size, "max_overflow": settings.db_max_overflow,
                "pool_recycle": 1800, "pool_timeout": 10,
                # Free databases sleep when idle and need a moment to wake up. Prepared
                # statements are off because hosts often share connections (PgBouncer).
                "connect_args": {"connect_timeout": 15, "prepare_threshold": None}}

engine = create_engine(settings.database_url, pool_pre_ping=True, **_options)
if engine.dialect.name == "sqlite":  # used by tests: enforce the same rules as PostgreSQL
    @event.listens_for(engine, "connect")
    def _enforce_foreign_keys(connection, _record):
        connection.execute("PRAGMA foreign_keys=ON")

SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)

class Base(DeclarativeBase):
    pass

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
