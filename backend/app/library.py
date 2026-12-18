"""The one place that adds a document to the library."""
from sqlalchemy.orm import Session

from .models import Chunk, Document
from .rag.embedding import MODEL_NAME, embed
from .rag.text import chunk_text, normalize


def add_document(db: Session, source_id: str, title: str, text: str, language: str, content_hash: str = "",
                 *, synthetic: bool = False, source_url: str = "", version: str = "v1",
                 pages: list[str] | None = None) -> tuple[Document, int]:
    """Split, embed and add. The caller commits. Pass `pages` to keep page numbers."""
    doc = Document(source_id=source_id, title=title, language=language, synthetic=synthetic,
                   content_hash=content_hash, source_url=source_url, version=version)
    db.add(doc)
    db.flush()
    parts = [(n, piece) for n, page in enumerate(pages, 1) if page.strip() for piece in chunk_text(page)] \
        if pages else [(None, piece) for piece in chunk_text(text)]
    db.add_all(Chunk(document_id=doc.id, chunk_index=i, page_number=page, text=piece,
                     normalized_text=normalize(piece), language=language,
                     embedding_json=embed(piece), embedding_model=MODEL_NAME)
               for i, (page, piece) in enumerate(parts))
    return doc, len(parts)
