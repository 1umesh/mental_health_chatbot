# Mental Wellbeing Telegram Bot

A Telegram chatbot that acts as a warm, non-judgmental listener. It replies in short, human sentences, asks gentle questions to help people open up, and remembers each user across conversations using a layered Redis + PostgreSQL memory.

> **Not a therapist.** This bot is a supportive companion, not a medical service. It does not diagnose, treat, or replace professional help.

---

## Features

- **Human, short replies:** a carefully designed system prompt gives the bot a friendly voice with light self-deprecating humor, no filler openers or closers, and no judgment.
- **Conversation memory:** recent chat is kept in Redis (last N messages, 30-day TTL), so returning users pick up where they left off.
- **Rolling summary:** every 20 messages a background task folds the conversation into a short summary, stored permanently in PostgreSQL and cached in Redis.
- **One reply at a time:** a per-user Redis lock (with auto-expiry) prevents overlapping replies and duplicate webhook deliveries.
- **Intent check:** out-of-scope messages get a canned reply instead of a model call, saving tokens.
- **Typing indicator** while the reply is being generated.
- **Zero-wait storage:** archiving and summarizing run as background tasks after the reply is sent.

## Architecture

```mermaid
flowchart TD
    A[Telegram user] --> B[FastAPI webhook]
    B --> C{User lock free?}
    C -- no --> X[Ignore message]
    C -- yes --> D[Intent check]
    D -- out of scope --> E[Canned reply]
    D -- ok --> F[Redis: recent chat + cached summary]
    F --> G[Gemini Flash via LangChain]
    G --> H[Save exchange to Redis]
    H --> I[Send reply to Telegram]
    I --> J[Release lock]
    I --> K[Background tasks]
    K --> L[Archive messages to PostgreSQL]
    K --> M[Count messages and update summary every 20]
```

### Where data lives

| Data | Store | Key / table | Lifetime |
|---|---|---|---|
| Recent conversation | Redis list | `chat:{telegram_id}` | last N messages, 30 days |
| Message counter | Redis | `msgcount:{telegram_id}` | 30 days |
| Summary cache | Redis | `summary:{telegram_id}` | 30 days |
| Per-user lock | Redis | `lock:{telegram_id}` | up to 60 seconds |
| Permanent summary | PostgreSQL | `Telegram_users.summary` | permanent |
| Full message archive | PostgreSQL | `messages` | permanent (optional) |
| Long-term facts | PostgreSQL | `memories` | permanent (planned) |

All tables are keyed by `telegram_id` with `ON DELETE CASCADE`, so deleting a user row removes everything linked to them.

## Tech stack

| Layer | Technology |
|---|---|
| API | Python 3.12, FastAPI, Uvicorn |
| LLM | Gemini Flash through LangChain |
| Cache and state | Redis |
| Database | PostgreSQL, SQLAlchemy (sync), psycopg |
| HTTP | httpx (single shared `AsyncClient`) |
| Validation | Pydantic |
| Messaging | Telegram Bot API (webhook) |
| Dev tunnel | ngrok or cloudflared |

## Performance

End-to-end reply latency, measured per step on a local machine:

| Step | Before | After |
|---|---|---|
| Intent check | 7.05 s | 0.64 s |
| Model reply | 5.93 s | 2.85 s |
| Telegram send | 0.89 s | 0.41 s |
| Redis, lock, saves | ~0 s | ~0 s |
| **Total** | **~13.9 s** | **~3.9 s** |

What made the difference: a lighter intent check, tuned model settings, a shared HTTP connection pool, and moving all database writes to background tasks.

## Project structure

Adjust the names below to match your repo.

```
.
├── main.py                 # FastAPI app, lifespan (HTTP client, tables, webhook)
├── routes.py               # Telegram webhook route
├── database.py             # engine, sessionmaker, Base
├── models.py               # Telegram_User, Message, Memory
├── llm/
│   └── chat.py             # prompt template, Gemini chain, generate_response
├── services/
│   ├── short_mem.py        # Redis history, lock helpers
│   └── summary.py          # rolling summary task and cache
├── telegram_service.py     # send_message, send_typing, set_webhook
├── .env
└── requirements.txt
```

## Getting started

### Prerequisites

- Python 3.12
- PostgreSQL
- Redis
- A Telegram bot token from [@BotFather](https://t.me/BotFather)
- A Gemini API key from [Google AI Studio](https://aistudio.google.com/)
- ngrok or cloudflared for local development

### Install Redis (macOS)

```bash
brew install redis
brew services start redis
redis-cli ping    # should print PONG
```

### Set up the project

```bash
git clone <your-repo-url>
cd <your-repo>
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### Environment variables

Create a `.env` file:

```env
TELEGRAM_BOT_TOKEN=your-bot-token
GOOGLE_API_KEY=your-gemini-api-key
DATABASE_URL=postgresql+psycopg://user:password@localhost:5432/dbname
REDIS_URL=redis://127.0.0.1:6379
```

Never commit this file. Add `.env` to `.gitignore`.

### Run

```bash
# 1. expose your local server
ngrok http 8000

# 2. put the https URL ngrok prints into set_webhook()

# 3. start the app
uvicorn main:app --reload --port 8000
```

On startup the app creates the database tables, starts the shared HTTP client, and registers the webhook. Message your bot on Telegram to test it.

> The free ngrok URL changes every time you restart the tunnel. If messages stop arriving, update the webhook URL.

## Safety and privacy

- The bot never claims to be human or a licensed professional.
- Messages about self-harm or crisis are meant to bypass any canned replies and get a caring, direct response that points to emergency services or a helpline (India: Tele-MANAS, 14416, verify current numbers before launch).
- Stored data is limited to a rolling summary, extracted facts, and an optional message archive. Retention follows the table above.
- Mental health conversations are sensitive. Use disk encryption and database backups with access controls, and review local data-protection requirements (for example India's DPDP Act, 2023) before opening the bot to real users.

## Roadmap

- [x] Telegram webhook bot with Gemini replies
- [x] Redis short-term memory with TTL
- [x] Per-user locking
- [x] Rolling summary (every 20 messages) with Redis cache and PostgreSQL storage
- [x] Background archiving to PostgreSQL
- [x] Long-term memory: durable facts extracted into the `memories` table
- [x] Episode digests: structured record per 20-message chunk (mood estimate, themes, wellbeing areas)
- [ ] Opt-in "reflection report" as a PDF, built from summaries, memories, and questionnaire results (no diagnosis)
- [ ] `/forget` command to delete all of a user's data
- [ ] Alembic migrations

## Disclaimer

This project is for supportive conversation and self-reflection only. It is not a medical device, does not provide diagnoses, and is not a substitute for professional mental health care. If you or someone you know is in crisis, contact local emergency services or a crisis helpline immediately.

## License

Add your license here (for example MIT).

## daily logs

making report takes 12 secs
and sending it takes 1.2 secs

