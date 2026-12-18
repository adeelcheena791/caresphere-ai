# Backend guide: how it works and how to change it

## Map

| Where | What it does |
|---|---|
| `app/main.py` | Starts the app, error answers, health checks |
| `app/config.py` | Every setting. Any of them can be set in `backend/.env` |
| `app/assistant/engine.py` | One question in, one answer out (chat and voice) |
| `app/assistant/handlers/` | One file per kind of question. **New features go here** |
| `app/assistant/messages.py` | Every sentence the assistant says, in 4 languages |
| `app/rag/` | Book search, emergency detection, language model |
| `app/integrations.py` | Outside sources: MedlinePlus, openFDA, PubMed, USDA, Google |
| `app/wellbeing/` | Readings, lab values, medicine names |
| `app/routers/` | Web addresses (API) |
| `app/core/` | Cache, rate limits, request protection, metrics |
| `app/models.py`, `alembic/versions/` | Database tables and their upgrades |

## Common changes

**Add a chat feature.** Create `app/assistant/handlers/sleep.py`. It is found automatically.

```python
from ...rag.evidence import has_word
from ..core import Turn, handler

@handler(order=55)
async def sleep_tips(turn: Turn):
    if not has_word(turn.question, ["sleep", "neend"]):
        return None            # not mine, the next handler tries
    return turn.reply("Your answer here.", mode="sleep")
```

Lower `order` runs first. Emergency is `0` and must stay first. If a handler crashes, the error is logged
and the next handler answers.

| Change | Edit |
|---|---|
| Teach a new Urdu/Hindi/Roman Urdu word | `app/rag/glossary.py`, add it to the list of its English meaning |
| Add a medicine brand | `app/wellbeing/medicines.py` |
| Add a lab test | `app/wellbeing/labs.py`, one `Test(...)` line |
| Add an emergency phrase | `app/rag/safety.py`, and add it to `tests/test_chat_assistant.py` |
| Change a sentence | `app/assistant/messages.py` |
| Add a language model provider | `PROVIDERS` in `app/rag/llm.py` |
| Add books | `python -m app.ingest_bulk --folder ... --source-name ... --approved` |
| Add a table or column | Edit `app/models.py`, then `alembic revision --autogenerate -m "name"`, then read the new file before using it |

After every change run the tests from `backend`:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

They never use the real database, keys, uploads or the internet.

## API added in this version

Interactive list: `http://127.0.0.1:8000/docs` (development only).

| Address | Purpose |
|---|---|
| `POST/GET /wellbeing/readings`, `GET /wellbeing/readings/{kind}/trend` | Blood pressure, sugar, weight, heart rate, temperature, oxygen |
| `/wellbeing/medications`, `/today`, `/{id}/log` | Own medicine list, today's doses, taken or skipped |
| `POST /wellbeing/interactions` | What official labels say about medicines together |
| `POST /wellbeing/labs/explain` | Values in a pasted report (not stored) |
| `POST /wellbeing/calculators/body` | BMI and daily energy for adults |
| `GET /wellbeing/summary` | One page to show a doctor |
| `POST /rag/feedback` | Helpful or not helpful |
| `GET /auth/sessions`, `DELETE /auth/sessions/{id or others}` | See and end logins |
| `POST /auth/password/change`, `PATCH /auth/me` | Password and profile |
| `GET /account/export`, `DELETE /account` | Download or delete own data |
| `GET /doctors/mine` | Own submitted doctor profiles |
| `GET /admin/overview`, `/admin/users`, `/admin/audit` | Admin numbers, users, history |
| `GET /admin/documents`, `DELETE /admin/documents/{id}` | Manage the library |
| `GET /health/ready` | Database reachable and up to date |

## Going live checklist

1. `APP_ENV=production`, a new random `SECRET_KEY` (32+ characters), the real `FRONTEND_ORIGIN`, and HTTPS.
2. Run `alembic upgrade head` as a deploy step. Automatic upgrades run only in development.
3. Behind a proxy, start uvicorn with `--proxy-headers --forwarded-allow-ips=<proxy address>`, otherwise every
   visitor shares one rate limit.
4. Rate limits, login lockout, caches and metrics are kept in each process. With more than one worker, move
   `app/core/ratelimit.py` and `app/core/cache.py` to Redis.
5. Connect an email service for password reset. Without one, users cannot receive the reset link.
6. Have a clinician review the emergency phrases, value ranges and translations.
7. The WHO texts are licensed CC BY-NC-SA: non-commercial use only. A paid product needs other permission.

## Added with the Gym Coach update

| Want to change | File |
|---|---|
| Exercises, machine guide, which ones are unsafe for whom | `app/fitness/exercises.py`, `rules.py` |
| Interview questions (the website shows new ones by itself) | `app/fitness/rules.py` |
| Meals and foods | `app/fitness/food.py` |
| Doctor-style questions and warning signs | `app/assistant/consult_data.py` |
| First steps for a high or low reading | `app/wellbeing/advice.py` |
| AI services and models | `app/rag/llm.py`, settings in `.env` |
| Make an administrator | `python -m app.make_admin person@example.com` |

The website talks to the server through its own `/api` address, so keys and the server's
address never reach the browser. A new outside service for pictures or data must also be
allowed in `frontend/next.config.mjs`.
