"""Brings the database to the newest version. Used on startup and by the seeds,
so a forgotten `alembic upgrade head` can no longer break the app."""
import logging

from alembic import command
from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy import inspect

from .config import BACKEND_DIR
from .database import engine

log = logging.getLogger("caresphere.migrate")
# The last version before the app managed migrations itself. Every later
# migration checks what exists first, so it is safe to continue from here.
_ADOPT_FROM = "e5f6a7b8c9d0"


def _config() -> Config:
    config = Config(str(BACKEND_DIR / "alembic.ini"))
    config.set_main_option("script_location", str(BACKEND_DIR / "alembic"))
    return config


def versions() -> tuple[str | None, str | None]:
    """(version of the database, newest version in the code)"""
    with engine.connect() as connection:
        current = MigrationContext.configure(connection).get_current_revision()
    return current, ScriptDirectory.from_config(_config()).get_current_head()


def upgrade_database() -> None:
    current, newest = versions()
    if current == newest:
        return
    if current is None:
        schema = inspect(engine)
        tables = set(schema.get_table_names())
        if "users" in tables:  # tables were made by an older seed script
            ready = {"rag_query_logs", "doctor_profiles", "documents"} <= tables and \
                "failure_reason" in {c["name"] for c in schema.get_columns("rag_query_logs")}
            if not ready:
                raise RuntimeError("The database has tables from an old, unknown version. "
                                   "Back it up, then run: alembic upgrade head")
            command.stamp(_config(), _ADOPT_FROM)
    command.upgrade(_config(), "head")
    log.info("Database upgraded to %s", newest)
