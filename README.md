<div align="center">

# CareSphere AI

**Your AI health companion, in English, Urdu, Roman Urdu and Hindi**

[![Check](https://github.com/adeelcheena791/caresphere-ai/actions/workflows/check.yml/badge.svg)](https://github.com/adeelcheena791/caresphere-ai/actions/workflows/check.yml)
![Next.js 15](https://img.shields.io/badge/Next.js-15-black?logo=nextdotjs)
![FastAPI](https://img.shields.io/badge/FastAPI-Python_3.12-009688?logo=fastapi&logoColor=white)
![PostgreSQL 16](https://img.shields.io/badge/PostgreSQL-16_+_pgvector-4169E1?logo=postgresql&logoColor=white)

### [Open the live website](https://caresphere-ai.vercel.app)

Created by **Muhammad Adeel Cheena**

<img src="docs/images/home.webp" alt="CareSphere AI home page" width="900">

</div>

CareSphere AI explains trusted medical information in plain language, asks follow-up questions, and
tells you when it is time to see a real doctor. Answers come from a library of about 1,050 health topics
(MedlinePlus and WHO) and name their sources.

> [!IMPORTANT]
> CareSphere AI gives general health information. It does not diagnose, prescribe or replace a
> doctor. In an emergency, contact your local emergency services.

## Features

| | |
|---|---|
| **Ask AI** | Health conversations with sources, follow-up questions and emergency warnings |
| **Speaking Avatar** | Talk by voice and hear the answer from an animated companion |
| **Gym Coach** | A short interview, then a weekly training plan, food plan, machine guide and diary |
| **My Health** | Readings, medicine times, checks for medicines that should not be mixed, and a page for your doctor |
| **Weather & Health** | Forecast, air quality, pollen and UV, with the best time to go outside |
| **Nearby Care & Doctors** | Hospitals, clinics and medical stores on a map; doctor profiles approved by an administrator |
| **Reports & Library** | Lab values explained simply, and health topics to read |

## Screenshots

| Speaking Avatar | Ask AI |
|---|---|
| <img src="docs/images/voice.webp" alt="Speaking Avatar page"> | <img src="docs/images/ask.webp" alt="Ask AI page"> |
| **Gym Coach** | **Weather & Health** |
| <img src="docs/images/gym.webp" alt="Gym Coach page"> | <img src="docs/images/weather.webp" alt="Weather and Health page"> |

## How it is built

```mermaid
flowchart LR
  U[Browser] --> W[Next.js website]
  W -->|/api| S[FastAPI server]
  S --> D[(PostgreSQL + pgvector)]
  S --> L[AI model services]
  S --> X[Open-Meteo, OpenStreetMap,<br>RxNorm, USDA]
```

- **Website:** Next.js 15, React 19, TypeScript, Leaflet
- **Server:** FastAPI, SQLAlchemy 2, Alembic, Python 3.12
- **AI:** searches the library first, then writes the answer. It supports several model services with
  automatic fallback, and still answers from the library without any key.
- **Security:** short-lived sessions with rotating refresh tokens, rate limits, a strict content security
  policy, an audit log, and one-time password reset links
- **Live setup:** Docker Compose with automatic HTTPS and daily backups

## Run it on your computer

You need [Docker](https://www.docker.com/), Python 3.12 and Node.js 22.

**1. Database**, in the project folder:

```bash
docker compose up -d
```

**2. Server**, in `backend` (Windows PowerShell):

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
.\.venv\Scripts\python.exe -m uvicorn app.main:app --port 8000
```

On Linux or macOS use `python3.12 -m venv .venv`, `cp .env.example .env` and `.venv/bin/python`.

**3. Health library**, once, in a second terminal in `backend`:

```powershell
.\.venv\Scripts\python.exe -m app.seed_books
.\.venv\Scripts\python.exe -m app.seed_medlineplus
```

**4. Website**, in `frontend`:

```bash
npm install
npm run dev
```

Open <http://127.0.0.1:3000>. For fuller AI answers, add one key to `backend/.env`; the file explains each option.

## Tests

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -q
```

The tests use a temporary database and never call outside services. GitHub runs them, the website build
and a private-data check on every push.

## Documentation

- [Going live](docs/DEPLOY.md): server, domain, updates and backups
- [Backend guide](docs/BACKEND_GUIDE.md): how the server works and how to change it
- [Knowledge sources](docs/KNOWLEDGE_SOURCES.md): where the information comes from, with licences

## Sources

MedlinePlus (U.S. National Library of Medicine), WHO (CC BY-NC-SA 3.0 IGO, non-commercial), Free Exercise DB,
USDA FoodData Central, RxNorm, Open-Meteo and © OpenStreetMap contributors. These organisations do
not endorse CareSphere AI.

## Author and licence

Designed and built by **Muhammad Adeel Cheena**, BS Software Engineering student at Zhengzhou
University, from Layyah, Pakistan.

© 2026 Muhammad Adeel Cheena. All rights reserved. See [LICENSE](LICENSE). Third-party content keeps its own licence.
