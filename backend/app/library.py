"""The one place that adds a document to the library."""
from sqlalchemy.orm import Session

from .models import Chunk, Document, uid
from .rag.embedding import MODEL_NAME, embed
from .rag.text import chunk_text, normalize


def add_documents(db: Session, items: list[dict]) -> list[tuple[Document, int]]:
    """Split, embed and add many at once: a few trips to the database instead of
    several for each document. The caller commits."""
    docs = [Document(id=uid(), source_id=i["source_id"], title=i["title"], language=i["language"],
                     synthetic=i.get("synthetic", False), content_hash=i.get("content_hash", ""),
                     source_url=i.get("source_url", ""), version=i.get("version", "v1")) for i in items]
    db.add_all(docs)
    db.flush()
    result = []
    for doc, item in zip(docs, items):
        pages = item.get("pages")
        parts = [(n, piece) for n, page in enumerate(pages, 1) if page.strip() for piece in chunk_text(page)] \
            if pages else [(None, piece) for piece in chunk_text(item["text"])]
        db.add_all(Chunk(document_id=doc.id, chunk_index=i, page_number=page, text=piece,
                         normalized_text=normalize(piece), language=doc.language,
                         embedding_json=embed(piece), embedding_model=MODEL_NAME)
                   for i, (page, piece) in enumerate(parts))
        result.append((doc, len(parts)))
    return result


def add_document(db: Session, source_id: str, title: str, text: str, language: str, content_hash: str = "",
                 *, synthetic: bool = False, source_url: str = "", version: str = "v1",
                 pages: list[str] | None = None) -> tuple[Document, int]:
    """One document. Pass `pages` to keep page numbers."""
    return add_documents(db, [{"source_id": source_id, "title": title, "text": text, "language": language,
                               "content_hash": content_hash, "synthetic": synthetic, "source_url": source_url,
                               "version": version, "pages": pages}])[0]
