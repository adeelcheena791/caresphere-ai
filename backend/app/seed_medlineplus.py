"""Adds about 1,000 health topics from MedlinePlus to the library.

Source: MedlinePlus, U.S. National Library of Medicine. The topic summaries are
public domain; the source is named under every answer.

    python -m app.seed_medlineplus                      add or refresh from data/
    python -m app.seed_medlineplus --from-xml topics.zip   rebuild data/ from a newer
        file downloaded at https://medlineplus.gov/xml.html, then refresh"""
import argparse
import gzip
import hashlib
import html
import json
import re
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

from sqlalchemy import select

from .config import BACKEND_DIR
from .database import SessionLocal
from .library import add_documents
from .migrate import upgrade_database
from .models import Document, MedicalSource

DATA = BACKEND_DIR / "data" / "medlineplus_topics.json.gz"
SOURCE = "MedlinePlus (U.S. National Library of Medicine)"


def _plain(summary: str) -> str:
    """HTML summary to paragraphs. List items become sentences."""
    text = re.sub(r"\s+", " ", summary)
    text = re.sub(r"<p[^>]*>\s*(?:<[^>]+>)*\s*(?:NIH|CDC|FDA|Centers for|National |Department of|U\.S\.|Agency|Office)"
                  r"[^.]{0,220}</p>\s*$", "", text)  # the closing line that only names an institute
    text = re.sub(r"</li>", ". ", text)
    text = re.sub(r"</(p|ul|ol|h\d)>", "\n\n", text)
    text = html.unescape(re.sub(r"<[^>]+>", "", text)).replace("\xa0", " ")
    text = re.sub(r"([.!?:;,])\s*\.(?=\s|$)", r"\1", text)
    return "\n\n".join(p for p in (" ".join(x.split()) for x in text.split("\n\n")) if p)


def read_xml(path: Path) -> list[dict]:
    raw = path.read_bytes()
    if path.suffix == ".zip":
        with zipfile.ZipFile(path) as z:
            raw = z.read(next(n for n in z.namelist() if n.endswith(".xml")))
    topics = []
    for t in ET.fromstring(raw).iter("health-topic"):
        text = _plain(t.findtext("full-summary") or "")
        if t.get("language") != "English" or len(text) < 120 or "©" in text or "copyright" in text.lower():
            continue
        aliases = [a.text.strip() for a in t.findall("also-called") if a.text]
        topics.append({"title": t.get("title"), "url": t.get("url"), "aliases": aliases[:4], "text": text})
    return topics


def _title(topic: dict) -> str:
    names = ", ".join(a for a in topic["aliases"] if len(a) < 40)[:120]
    return f"{topic['title']} ({names})" if names else topic["title"]


def seed_medlineplus(topics: list[dict] | None = None) -> int:
    """Adds new topics, replaces changed ones, leaves the rest. Safe to repeat."""
    upgrade_database()
    if topics is None:
        topics = json.loads(gzip.decompress(DATA.read_bytes()))
    new = []
    with SessionLocal() as db:
        source = db.scalar(select(MedicalSource).where(MedicalSource.name == SOURCE))
        if not source:
            source = MedicalSource(name=SOURCE, publisher="U.S. National Library of Medicine",
                                   url="https://medlineplus.gov", licence_name="Public domain (U.S. government work)",
                                   licence_url="https://medlineplus.gov/about/using/usingcontent/",
                                   approval_status="approved")
            db.add(source)
            db.flush()
        existing = {d.source_url: d for d in db.scalars(select(Document).where(Document.source_id == source.id))}
        for topic in topics:
            title = _title(topic)
            digest = hashlib.sha256(f"{title}\n{topic['text']}".encode()).hexdigest()
            old = existing.get(topic["url"])
            if old and old.content_hash == digest:
                continue
            if old:
                db.delete(old)
                db.flush()
            new.append({"source_id": source.id, "title": title, "text": topic["text"], "language": "en",
                        "content_hash": digest, "source_url": topic["url"]})
        add_documents(db, new)
        db.commit()
    return len(new)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--from-xml", type=Path)
    args = parser.parse_args()
    if args.from_xml:
        found = read_xml(args.from_xml)
        if len(found) < 500:
            raise SystemExit(f"Only {len(found)} topics found. The file looks wrong, so nothing was changed.")
        DATA.parent.mkdir(exist_ok=True)
        DATA.write_bytes(gzip.compress(json.dumps(found, ensure_ascii=False).encode(), mtime=0))
    print(f"MedlinePlus library: {seed_medlineplus()} topics added or refreshed.")
