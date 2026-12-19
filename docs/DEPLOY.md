# Uploading to GitHub and going live

Simple steps, in order. Nothing here is done for you automatically.

## 1. Where your private data is

| Private thing | Where it is | Uploaded to GitHub? |
|---|---|---|
| Your API keys | `backend/.env` (your computer), `.env` (your server) or Vercel's Environment Variables | Never, `.gitignore` blocks it |
| Patient accounts, chats, readings | The database, in Docker | Never |
| Doctor photos people upload | The database (older ones in `backend/uploads/`) | Never |
| Backups | `backups/` next to the project (server) | Never, `.gitignore` blocks it |

The website part never receives a key. Only the server part knows them.

## 2. Before every upload

```powershell
python scripts/check_private.py
```

It must say **Safe to upload**. GitHub runs the same check again after the upload.

If a key was ever uploaded by mistake: make a new key on the provider's website and
delete the old one. Deleting the file is not enough, because GitHub keeps old versions.

Also check before making the project **public**: photos of real people (the doctor and
founder photos), and the doctor's phone number in `backend/app/directory.py`. A
**private** repository is the safer choice.

## 3. Turn on AI answers

Open `backend/.env`, paste one key, restart the server part.

- Free to start: `GROQ_API_KEY=` from https://console.groq.com/keys
- A second free key (`OPENROUTER_API_KEY=`) takes over when the first is busy.
- Grok (xAI, paid): `XAI_API_KEY=` from https://console.x.ai. Set a monthly
  spending limit in the xAI console first. Put `xai` first in
  `LLM_PROVIDER_CHAIN` so Grok answers first and the free keys are the backup.
- Other paid service later: fill in `LLM_BASE_URL`, `LLM_API_KEY` and `LLM_MODEL`.
  It is used first and the free ones stay as a backup. No code changes.

When the server starts it prints `LLM=groq`. If a key is wrong it prints the reason.

## 4. Going live for free: Vercel + Neon (no card needed)

Vercel runs the website and the server part together, at one free address such as
`https://caresphere-ai.vercel.app`. Neon keeps the database. `vercel.json` in the main
folder already holds all the build settings.

1. **Database.** Sign in at https://neon.com with GitHub. Make a project named `caresphere`,
   region **AWS Asia Pacific (Singapore)**. Press **Connect** and copy the address that
   starts with `postgresql://`. It contains a password: never share it or put it in a file
   that is uploaded.
2. **Secret key.** On your computer, make one and copy it:
   `python -c "import secrets; print(secrets.token_urlsafe(48))"`
3. **Website.** Sign in at https://vercel.com with GitHub (free **Hobby** plan), press
   **Add New > Project** and import `caresphere-ai`. Name the project `caresphere-ai`,
   because the name becomes the address. Leave the build settings as they are.
4. Under **Environment Variables** add these, then press **Deploy**:

   | Name | Value |
   |---|---|
   | `DATABASE_URL` | the address from step 1 |
   | `SECRET_KEY` | the key from step 2 |
   | `GROQ_API_KEY` (and others, optional) | your AI keys |
   | `NEXT_PUBLIC_SAME_AS` (optional) | your GitHub or LinkedIn page, for Google |
   | `SMTP_HOST`, `SMTP_USERNAME`, `SMTP_PASSWORD`, `SMTP_FROM` (later) | password reset emails |

   The first build makes the tables and loads the books by itself.
5. Register your own account on the live website. Then make it the administrator from your
   computer, in the `backend` folder (close the window afterwards):
   ```powershell
   $env:DATABASE_URL = "paste the address from step 1"
   .\.venv\Scripts\python.exe -m app.make_admin you@example.com
   ```
6. In Vercel, **Settings**, look for the choice about using your content for AI training and
   turn it off. On the free plan it is on by default.

**Updating:** upload to GitHub (`git push`). Vercel builds the new version and switches to it
only when the build worked. In Vercel you can go back to an older version with one click.

**Good to know**
- The Hobby plan is for **personal, non-commercial** use. Vercel can pause the site for the
  month when a free limit is passed. If you charge money, use a paid plan or section 5.
- Vercel's terms do not allow health data that falls under the US law HIPAA. This setup is
  for showing the project, not for a clinic's patient records.
- After a quiet time the first visit takes a few seconds, because the free parts wake up.
- In mainland China `vercel.app` addresses often open only with a VPN.
- Make your own copy of the database now and then (Docker must be running):
  `docker run --rm postgres:17 pg_dump "paste the address" > caresphere-backup.sql`
  This file holds private data. Keep it out of the project folder.

## 5. Going live on your own server

**What you need**
- A Linux server (Ubuntu 24.04 is fine) with **2 GB memory or more** and 20 GB disk.
  Any provider works: Hetzner, DigitalOcean, Contabo, AWS Lightsail and others.
- A domain name. At your domain seller, add an **A record** that points the domain
  (and `www` if you want it) to the server's IP address. Wait until it works.
- Docker on the server: `curl -fsSL https://get.docker.com | sh`
- Only ports 22 (SSH), 80 and 443 open: `ufw allow OpenSSH && ufw allow 80 && ufw allow 443 && ufw enable`

**Steps**
1. Copy the project to the server, for example with `git clone` from your private repository.
2. In the project folder: `cp .env.example .env`, then open `.env` and fill in
   `DOMAIN` (without https://), `SECRET_KEY`, `POSTGRES_PASSWORD` and your keys.
   Make each secret with: `python3 -c "import secrets; print(secrets.token_urlsafe(48))"`
   Never reuse the ones from your computer. Keep a private copy of `.env`: without
   `POSTGRES_PASSWORD` the backups cannot be opened by this setup.
3. `docker compose -f docker-compose.prod.yml up -d --build`
   The first start takes about 5 minutes (building, then loading the books).
4. Check: `docker compose -f docker-compose.prod.yml ps` must show every part as
   `healthy` or `running`. Then open `https://your-domain`. The HTTPS certificate is made
   automatically. If the page does not open, the domain does not point to the server yet.
5. Register your own account on the website, then make it the administrator:
   `docker compose -f docker-compose.prod.yml exec backend python -m app.make_admin you@example.com`

The books load by themselves at the first start. Demo accounts are never created.

**Update to a new version:** `git pull`, then step 3 again. The database upgrades itself.
Visitors may see an error for about a minute while the new version starts.

**Backups happen by themselves** every day after 02:00 server time (`BACKUP_HOUR`), into the `backups/` folder next to the project:
the database with the doctor photos (`db-DATE.dump`) and any older photo files (`photos-DATE.tar.gz`).
The last 14 days are kept (`BACKUP_KEEP_DAYS` in `.env`). The server can break, so
copy that folder to your own computer every week, for example:
`scp -r root@your-server:~/caresphere-ai/backups ./caresphere-backups`
To see whether the last one worked: `docker compose -f docker-compose.prod.yml logs backup --tail 5`

**Restore a backup** (this replaces everything in the live database with the backup):
```
docker compose -f docker-compose.prod.yml stop backend
docker compose -f docker-compose.prod.yml exec -T db pg_restore -U caresphere -d caresphere --clean --if-exists < backups/db-DATE.dump
docker compose -f docker-compose.prod.yml start backend
```
Try this once on a test server before you need it.

**When something is wrong:** `docker compose -f docker-compose.prod.yml logs backend --tail 50`
shows the server's messages (they never contain keys or passwords).

## 6. Before real patients use it

- [ ] Password reset emails: fill in `SMTP_HOST`, `SMTP_USERNAME`, `SMTP_PASSWORD` and `SMTP_FROM` in `.env` (see the
  examples there; Brevo has a free plan). Then try "Forgot password" with your own account. At the email
  service, verify your domain (it shows you the DNS records to add) so the emails do not land in spam.
- [ ] A doctor has reviewed the medical texts (`consult_data.py`, `advice.py`, gym rules).
- [ ] A privacy policy and terms page. Health data has special legal rules in most countries.
- [ ] The WHO book texts are for **non-commercial** use. If you charge money, remove them or ask WHO. MedlinePlus has no such limit.
- [ ] If you use the free Gemini plan, Google may read the questions. Use a paid plan for real patients.
- [ ] Air and weather (My Health and the Weather page) come from Open-Meteo, free for **non-commercial** use. If you charge money, buy their small plan or remove the card. Medicine names come from RxNorm (U.S. National Library of Medicine), free with no limit on use.
- [ ] Maps: OpenStreetMap's free map pictures are for modest traffic. With many visitors, use a paid map service.
- [ ] Try restoring a backup once.
- [ ] Grok (xAI) is paid: set a monthly spending limit in the xAI console before adding `XAI_API_KEY`.
