"""Load the WHO book packs in library/ into the database (idempotent).

Run: .\\.venv\\Scripts\\python.exe -m app.seed_books
Only adapted WHO fact sheets under CC BY-NC-SA 3.0 IGO with attribution.
Source URL is stored as document metadata, not shown inside answers.
"""
import hashlib
import re
from pathlib import Path

from sqlalchemy import select

from .database import SessionLocal
from .library import add_document
from .migrate import upgrade_database
from .models import Document, MedicalSource

ROOT = Path(__file__).resolve().parents[2]
PACKS = ["library/starter-pack-who", "library/big-pack-who", "library/new-pack-who"]


def seed_books() -> int:
    upgrade_database()
    added = 0
    with SessionLocal() as db:
        source = db.scalar(select(MedicalSource).where(
            MedicalSource.name == "World Health Organization"))
        if not source:
            source = MedicalSource(
                name="World Health Organization", publisher="WHO",
                url="https://www.who.int/", licence_name="CC BY-NC-SA 3.0 IGO",
                approval_status="approved")
            db.add(source)
            db.flush()
        for pack in PACKS:
            folder = ROOT / pack
            if not folder.is_dir():
                print(f"WARNING: book folder missing, skipped: {folder}")
                continue
            files = sorted(folder.glob("who_*.txt"))
            pack_added = pack_skipped = 0
            for path in files:
                raw = path.read_text(encoding="utf-8", errors="ignore")
                digest = hashlib.sha256(raw.encode()).hexdigest()
                # Older bulk ingestion hashed the stripped text and used the
                # file name as the title, so check both forms. Without this,
                # the starter/big packs load a second time as duplicates.
                digests = {digest, hashlib.sha256(raw.strip().encode()).hexdigest()}
                title = raw.splitlines()[0].strip() if raw.splitlines() else path.stem
                titles = {title, path.stem.replace("_", " ").replace("-", " ")}
                if db.scalar(select(Document).where(Document.content_hash.in_(digests))) or \
                        db.scalar(select(Document).where(Document.title.in_(titles))):
                    pack_skipped += 1
                    continue
                m = re.search(r"Source:\s*(\S+)", raw)
                body = raw.split("\n\n", 1)[-1].strip()
                add_document(db, source.id, title, body, "en", digest,
                             source_url=m.group(1) if m else "")
                added += 1
                pack_added += 1
            print(f"{pack}: {len(files)} files, {pack_added} new, "
                  f"{pack_skipped} already loaded.")
        db.commit()
    print(f"WHO book packs loaded: {added} new documents.")
    return added


if __name__ == "__main__":
    seed_books()
