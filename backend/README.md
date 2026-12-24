# Sauti 2050 — WhatsApp backend

Python + SQL backend for **Sauti 2050**, the WhatsApp service that helps young Tanzanians understand
*Dira ya Taifa ya Maendeleo 2050*. It is complete and runs today in **simulator mode**; going live only needs
the **Meta WhatsApp Cloud API** credentials and an **AI module** key (see *Go-live checklist*).

```
Young person ─▶ WhatsApp ─▶ Meta Cloud API ─▶ POST /webhook (FastAPI: verify signature, store, ack at once)
                                                      │
                                                Redis queue (one job per conversation)
                                                      │
                                    Worker: read pause → ✓✓ blue + "typing…" → engine → paced replies
                                        │                    │                         │
                                  PostgreSQL           Knowledge search            AI module
                               (users, chats, polls,  (approved Dira 2050 docs)   (OpenAI GPT-6.2 Sol /
                                passages, reviews)                                 GPT-6 Luna / HTTP)
Staff ─▶ /admin dashboard: approve documents, polls and answers · poll results by region · simulator
```

## What the bot does (workplan flow)

1. **Find** — a user searches `sauti2050`, taps a wa.me link or scans the QR code, and says "Habari".
2. **Welcome + consent** — new users get a warm welcome, a short privacy notice with *Nakubali / Sikubali*
   buttons, then pick their **region** (zones → regions, or just type "Moshi") and **age group** (or type "22").
   A question asked before consent is remembered and answered right after onboarding.
3. **Menu** — three buttons: **🤖 Dira AI · 📈 Dira Tracker · 🗳️ Sauti Yangu**. Any free text is treated as a
   Dira AI question, so nobody has to press buttons.
4. **Dira AI** — searches the approved official documents, the AI writes a short answer in simple Kiswahili,
   and the bot adds the source (`📄 Chanzo: Dira 2050, uk. 9`). Off-topic requests (homework, code, general
   chat) are refused politely and the menu comes back. Politics stays neutral. Self-harm messages get a safe
   reply with the 116 helpline. Staff-approved answers are reused for near-identical questions.
5. **Dira Tracker** — pick a sector (Kilimo, TEHAMA, Uchumi wa buluu, Nishati, Michezo na sanaa) and receive
   an image card with its 2050 goals and sourced figures; a designer's chart uploaded in the dashboard replaces it.
6. **Sauti Yangu** — the weekly poll: one vote per person, then thanks and results for the user's region
   (national results when the region has fewer than 5 votes, so nobody can be identified).
7. **Weekly reminder** — only to users who consented; inside the 24-hour window it is a normal interactive
   message, outside it the Meta-approved template. **STOP** stops reminders, **ANZA** restarts, **FUTA** deletes
   all the user's data.
8. **Monitoring** — staff see poll results by region and review a random sample of answers in `/admin`.

## The "human" feel

| Behaviour | How it works |
| --- | --- |
| **Blue ticks** | After a short *reading* pause (0.7–2.8 s, longer for longer messages; quicker for button taps) the newest message is marked read — WhatsApp turns every earlier message blue too. |
| **Typing indicator** | Shown in the same call as the read receipt (`status: read` + `typing_indicator`), kept alive every 20 s while the AI works (WhatsApp hides it after 25 s). |
| **Natural pace** | Each message waits a typing time that matches its length (about 26 characters/second, levelling off after 120 characters, max 6.5 s). Time spent generating the answer counts toward it, so slow answers are never delayed further. |
| **Two messages, not a wall of text** | Replies over `MAX_PART_CHARS` (520) are split into **two** messages at the best boundary — paragraph, then sentence (never inside `*bold*`, a link or "uk."). A short pause and fresh "typing…" come between them. The first part quotes the user's question; the source line stays on the last part. Anything longer still is kept for **"zaidi"** ("more"). |
| **Bursts** | "Habari" + "naomba msaada" sent seconds apart are answered together, in order. |
| **Never robotic** | Several Kiswahili variants per message (never the same one twice in a row), replies to *Mambo* → "Poa!", *Shikamoo* → "Marahaba!", time-of-day greetings, the user's first name used sparingly, and an honest answer when asked "wewe ni roboti?". |

All of it is tunable: `HUMANIZE`, `HUMANIZE_SPEED`, `TYPING_CHARS_PER_SECOND`, `MAX_PART_CHARS`, `QUOTE_QUESTION_IN_ANSWER`.

## Run it locally (no Meta / AI keys needed)

```bash
cd backend
uv venv --python 3.12 .venv            # or: python -m venv .venv
uv pip install -r requirements-dev.txt # or: .venv/Scripts/pip install -r requirements-dev.txt
cp .env.example .env                   # set SECRET_KEY, ADMIN_USERNAME, ADMIN_PASSWORD
.venv/Scripts/python -m uvicorn app.main:app --reload    # Linux/macOS: .venv/bin/python
```

Open **http://localhost:8000/admin**, sign in, and use **💬 Simulator**: it is a WhatsApp-style phone that talks
to the *real* pipeline (webhook ingestion → queue → worker → humanised delivery), so you see ✓✓ turn blue,
"inaandika…", split replies, buttons and lists exactly as users will. You can test a phone-number user or a
**username-only (BSUID)** user.

On first start the database is migrated and seeded with: short Kiswahili summaries of the official Dira 2050
documents (each tagged with its official page), the 5 tracker sectors, 3 approved answers and a demo poll.

## Go-live checklist

**Meta (WhatsApp Cloud API)** — in `.env`:

1. `WHATSAPP_MODE=meta`, `META_ACCESS_TOKEN` (permanent System User token with `whatsapp_business_messaging`
   and `whatsapp_business_management`), `META_PHONE_NUMBER_ID`, `META_WABA_ID`, `META_APP_SECRET`,
   `META_VERIFY_TOKEN` (any long secret), `META_GRAPH_VERSION=v27.0`.
2. Deploy behind HTTPS on your domain and set `PUBLIC_BASE_URL`.
3. In the Meta app → WhatsApp → Configuration, set the callback URL to `https://<domain>/webhook`, the verify
   token to `META_VERIFY_TOKEN`, and subscribe to the **messages** field. The GET handshake and the
   `X-Hub-Signature-256` check are built in; unsigned requests are rejected.
4. Submit the reminder template (below), then set `REMINDERS_ENABLED=true`.

Test users created in the simulator keep going to the simulator even in `meta` mode, so staff can keep testing
in production without messaging real numbers.

**AI module** — either:

- **OpenAI** (workplan): `AI_PROVIDER=openai`, `OPENAI_API_KEY`. Defaults: `OPENAI_MODEL=gpt-6.2-sol`,
  `OPENAI_FALLBACK_MODEL=gpt-6-luna` (20× cheaper: $0.10/$0.50 vs $2/$10 per 1M tokens),
  `OPENAI_REASONING_EFFORT=low`, `text-embedding-3-small`, `omni-moderation-latest`. Uses the Responses API with
  a strict JSON schema; if a model rejects a parameter it degrades gracefully and falls back to the second model.
  Then run `python -m app.cli embed` once so search also uses embeddings.
- **Your own AI service**: `AI_PROVIDER=http`, `AI_MODULE_URL`, optional `AI_MODULE_EMBED_URL`, `AI_MODULE_API_KEY`.

  ```
  POST {AI_MODULE_URL}
  {"question": "...", "user": {"name": "Asha", "region": "Mwanza", "age_group": "20–24"},
   "history": [{"question": "...", "answer": "..."}],
   "passages": [{"number": 1, "citation": "Dira 2050, uk. 9", "text": "..."}]}
  → {"on_topic": true, "answer": "...", "used_passages": [1], "follow_up": ""}

  POST {AI_MODULE_EMBED_URL}  {"texts": ["..."]}   → {"embeddings": [[0.1, ...], ...]}   (optional)
  POST {AI_MODULE_URL}/moderate  {"text": "..."}   → {"flagged": false, "categories": []} (optional)
  ```

**Content** — upload the official PDFs in **Nyaraka** (or `python -m app.cli ingest …`), set the page offset so
citations show printed page numbers, approve them, then archive the seed summaries.

### Reminder template to submit to Meta

- Name `sauti_kura_ya_wiki`, language **Swahili (sw)**, category **Marketing**.
- Body: `Habari! 🗳️ Kura ya wiki hii ya Sauti 2050 iko tayari: *{{1}}* Gusa "Piga kura" kutoa sauti yako. Andika STOP kusimamisha vikumbusho.`
  (`{{1}}` = the poll question; sample: *Ni sekta ipi itatengeneza ajira nyingi zaidi kwa vijana?*)
- Button: quick reply **"Piga kura"**. The backend sends payload `poll:open` and opens the poll when it is tapped.

## Dashboard (`/admin`)

Muhtasari (users by region and age, Dira AI outcomes, median reply time, messages sent this month) · Simulator ·
**Kagua majibu** (random sample of 20, mark good / flag / correct; corrections become approved answers) ·
**Nyaraka** (upload → review → approve; quality warnings for broken PDF text) · **Majibu rasmi** ·
**Kura** (draft → approve → activate; results by region and age; CSV export) · **Dira Tracker** (edit figures,
upload the designer's charts) · **Vikumbusho** (dry-run count, send now, history) · **Kumbukumbu** (audit log).
Security: scrypt password hashes, signed session cookie, CSRF on every form, login throttling.

## Command line

```bash
python -m app.cli create-admin amina --role staff
python -m app.cli ingest DIRA_2050.pdf --title "Dira ya Taifa ya Maendeleo 2050" --short-title "Dira 2050" --page-offset 3 --approve
python -m app.cli embed
python -m app.cli reminders --dry-run
python -m app.cli eval maswali-150.csv --model gpt-6-luna   # Week 3: grade 150 Kiswahili test questions per model
```

## Production (one VPS, Docker)

```bash
cp .env.example .env   # fill it in, APP_ENV=production, POSTGRES_PASSWORD, SECRET_KEY
docker compose up -d --build
docker compose up -d --scale worker=2      # more workers when traffic grows
```

`api` serves the webhook and dashboard; `worker` answers conversations; PostgreSQL and Redis are included.
Without `REDIS_URL` the API runs its own in-process worker (fine for development, single process only).

### HTTPS proxy and visitor IP addresses

The API is published on `127.0.0.1:8000` only, so nothing outside the server can reach it directly. (Docker's
published ports skip host firewalls such as ufw, so never publish it on all addresses.) Run an HTTPS proxy on the
same server in front of it, for example Caddy in `/etc/caddy/Caddyfile`:

```
api.example.com {
    reverse_proxy 127.0.0.1:8000
}
```

The website chatbot's rate limits and the admin login lockout use each visitor's IP address. The app takes it from
the proxy's `X-Forwarded-For` header, but only for requests that come from Docker's private networks, which is
where the proxy connects from (`FORWARDED_ALLOW_IPS` in the Dockerfile). If your proxy connects from somewhere
else, set `FORWARDED_ALLOW_IPS` in `.env` to its address. Never set it to `*`: the app would then believe any
address a visitor writes in the header. If a CDN such as Cloudflare sits in front of the proxy, configure the
proxy to trust the CDN's address ranges, or every visitor will look like the CDN.

## Data and privacy

Tables: `users` (BSUID and/or phone, region, age group, consent, state), `inbound_messages` /
`outbound_messages` (with delivery and read status from Meta), `documents` / `chunks` (passages + embeddings),
`qa_logs` (every question and answer, for review), `curated_answers`, `polls` / `poll_votes`, `sectors`,
`media_assets` (cached WhatsApp media ids), `reminder_runs`, `admin_users`, `audit_log`, `sim_events`, `metrics`.

- Raw webhook payloads are cleared after 30 days and message text after 180 days (configurable).
- **FUTA** deletes the user and their messages; their votes stay only as anonymous totals.
- Phone numbers are masked in logs. A public privacy notice is served at `/faragha`.
- Webhooks are de-duplicated, so a message Meta delivers twice gets one reply.

## Tests

```bash
.venv/Scripts/python -m pytest -q
```

They cover exact Meta payloads (read receipt + typing indicator, `to` vs `recipient` for BSUID users, limits,
templates), webhook signature checks and parsing, retries, the two-message splitter, typing/reading timing and
delivery order, whole conversations (onboarding, Dira AI with citations, off-topic, politics, self-harm, polls,
tracker, STOP/ANZA/FUTA, voice notes, duplicates), and the real app (migrations, admin, simulator round trip).
