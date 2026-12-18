# CareSphere RAG Library

Put approved books/documents in `library/inbox/` (.txt, .md, .pdf).

Rules:
- Only sources with clear licence or permission. No pirated books.
- Scanned image PDFs need OCR (later phase) — they will be reported skipped/empty.
- Duplicate files are skipped automatically.

Ingest command (from backend folder):
```
.venv\Scripts\python -m app.ingest_bulk --folder ..\library\inbox --source-name "Source Name" --licence "Licence Name" --approved
```

After ingestion, Ask page searches the whole library. If LLM API is down,
answers are exact cited passages from your books (retrieval-only mode).
