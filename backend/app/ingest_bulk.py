"""Bulk book/document ingestion for CareSphere RAG library.

Usage (from backend folder):
  python -m app.ingest_bulk --folder ../library/inbox --source-name "My Approved Source" \
      --licence "CC BY 4.0" --approved

Rules:
- Only ingest sources you have licence/permission for. --approved is your explicit confirmation.
- Supports .txt, .md, .pdf. Scanned image PDFs need OCR later (reported as skipped).
- Duplicate files (same content hash) are skipped automatically.
- Language auto-detected per document: en / ur / roman_ur / hi.
"""
import argparse, hashlib, json, sys
from pathlib import Path
from sqlalchemy import select
from .database import SessionLocal
from .library import add_document
from .migrate import upgrade_database
from .models import Document, MedicalSource
from .rag.text import detect_language

SUPPORTED = {".txt", ".md", ".pdf"}

def read_pages(path: Path) -> list[str]:
    """The text of each page. Text files count as one page."""
    if path.suffix.lower() == ".pdf":
        from pypdf import PdfReader
        return [page.extract_text() or "" for page in PdfReader(str(path)).pages]
    return [path.read_text(encoding="utf-8", errors="ignore")]

def ingest_folder(folder: Path, source_name: str, licence: str, approved: bool,
                  synthetic: bool = False, publisher: str = "") -> dict:
    if not approved:
        raise SystemExit("Refusing: pass --approved only after licence/permission check for this source.")
    upgrade_database()
    report = {"added": [], "skipped_duplicate": [], "skipped_empty": [], "failed": [], "total_chunks": 0}
    files = sorted(p for p in folder.rglob("*") if p.is_file() and p.suffix.lower() in SUPPORTED
                   and not p.name.lower().startswith("manifest"))
    with SessionLocal() as db:
        source = db.scalar(select(MedicalSource).where(MedicalSource.name == source_name))
        if not source:
            source = MedicalSource(name=source_name, publisher=publisher, licence_name=licence,
                                   approval_status="approved")
            db.add(source); db.flush()
        elif source.approval_status != "approved":
            raise SystemExit(f"Source '{source_name}' exists but is not approved. Review licence first.")
        for path in files:
            try:
                pages = read_pages(path)
                text = "\n\n".join(pages).strip()
                if len(text) < 50:
                    report["skipped_empty"].append(path.name); continue
                digest = hashlib.sha256(text.encode()).hexdigest()
                if db.scalar(select(Document).where(Document.content_hash == digest)):
                    report["skipped_duplicate"].append(path.name); continue
                language = detect_language(text[:2000])
                _, count = add_document(db, source.id, path.stem.replace("_", " ").replace("-", " "), text, language,
                                        digest, synthetic=synthetic, pages=pages if len(pages) > 1 else None)
                db.commit()
                report["added"].append({"file": path.name, "language": language, "chunks": count})
                report["total_chunks"] += count
                print(f"Added: {path.name} [{language}] {count} chunks")
            except Exception as exc:
                db.rollback()
                report["failed"].append({"file": path.name, "error": str(exc)[:200]})
                print(f"Failed: {path.name}: {exc}")
    print(json.dumps({k: (len(v) if isinstance(v, list) else v) for k, v in report.items()}, indent=2))
    return report

def main():
    parser = argparse.ArgumentParser(description="Bulk ingest approved books/documents into CareSphere RAG")
    parser.add_argument("--folder", required=True)
    parser.add_argument("--source-name", required=True)
    parser.add_argument("--licence", default="")
    parser.add_argument("--publisher", default="")
    parser.add_argument("--approved", action="store_true", help="I confirm licence/permission checked")
    parser.add_argument("--synthetic", action="store_true", help="Mark documents synthetic/demo")
    args = parser.parse_args()
    folder = Path(args.folder)
    if not folder.exists():
        raise SystemExit(f"Folder not found: {folder}")
    ingest_folder(folder, args.source_name, args.licence, args.approved, args.synthetic, args.publisher)

if __name__ == "__main__":
    main()
