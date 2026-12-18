"""An existing database must be upgraded without losing anything."""
import os
import subprocess
import sys
from sqlalchemy import create_engine, inspect, text
from app.config import BACKEND_DIR


def run(url, code):
    env = {**os.environ, "DATABASE_URL": url}
    r = subprocess.run([sys.executable, "-c", code], cwd=BACKEND_DIR, env=env, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr[-1500:]


def test_old_database_keeps_its_data(tmp_path):
    url = f"sqlite:///{tmp_path / 'old.db'}"
    run(url, "from alembic import command; from app.migrate import _config; command.upgrade(_config(), 'e5f6a7b8c9d0')")
    engine = create_engine(url)
    with engine.begin() as c:
        c.execute(text("INSERT INTO users (id,email,password_hash,display_name,preferred_language,status,email_verified,created_at,updated_at)"
                       " VALUES ('u1','a@b.c','h','A','en','active',0,'2026-01-01','2026-01-01')"))
        c.execute(text("INSERT INTO conversations (id,user_id,title,language_detected,created_at) VALUES ('c1','u1','T','en','2026-01-01')"))
        c.execute(text("INSERT INTO messages (id,conversation_id,role,content,language,created_at) VALUES ('m1','c1','user','hello','en','2026-01-01')"))
    for _ in range(2):  # running it again changes nothing
        run(url, "from app.migrate import upgrade_database; upgrade_database()")
    with engine.connect() as c:
        assert c.execute(text("SELECT content, meta_json FROM messages")).one() == ("hello", None)
    assert {"health_readings", "medications", "medication_logs", "message_feedback"} <= set(inspect(engine).get_table_names())
    engine.dispose()


def test_database_made_without_migrations_is_adopted(tmp_path):
    url = f"sqlite:///{tmp_path / 'seeded.db'}"
    run(url, "from app.database import Base, engine; import app.models; Base.metadata.create_all(engine)\n"
             "from app.migrate import upgrade_database, versions; upgrade_database(); a, b = versions(); assert a == b")


def test_models_match_the_migrations(tmp_path):
    url = f"sqlite:///{tmp_path / 'new.db'}"
    run(url, "from app.migrate import upgrade_database; upgrade_database()\n"
             "from app.database import Base, engine; import app.models\nfrom sqlalchemy import inspect\n"
             "i = inspect(engine)\n"
             "for t in Base.metadata.tables.values():\n"
             "    have = {c['name'] for c in i.get_columns(t.name)}\n"
             "    assert have == {c.name for c in t.columns}, (t.name, have)")
