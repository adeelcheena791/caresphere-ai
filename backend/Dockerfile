# Built from the project folder, because the books are in library/.
FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /srv/backend
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/alembic.ini ./
COPY backend/alembic ./alembic
COPY backend/app ./app
COPY backend/data ./data
COPY library /srv/library
RUN useradd --create-home app && mkdir -p uploads/doctors && chown -R app uploads
USER app
EXPOSE 8000
HEALTHCHECK --interval=15s --timeout=5s --start-period=90s --retries=5 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=4)"
# Upgrade the database, load the books (only what is new), then serve.
CMD ["sh", "-c", "alembic upgrade head && python -m app.seed_books && python -m app.seed_medlineplus && exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
