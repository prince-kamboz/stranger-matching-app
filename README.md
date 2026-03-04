# Stranger Matching App

A minimal Omegle-style video chat app built with FastAPI, Redis, LiveKit, and Next.js. It pairs two users at a time, issues LiveKit access tokens, and provides a modern UI with Start/Next/Leave controls. This version adds a full Postgres-backed user system with profiles, sessions, friends, blocks, and reports.

## Features

- Email + password login with access + refresh tokens
- Multi-device sessions (refresh tokens stored per device)
- Public profiles with `user_name`
- Friends: requests, accept, revoke
- Safety: block + report
- 1:1 matching with LiveKit
- Redis-backed queue + active sessions
- Alembic migrations

## Project Structure

- `app/main.py` FastAPI app
- `app/controllers/` API routes
- `app/models/` SQLAlchemy models
- `app/security.py` JWT + password hashing
- `app/db.py` DB session config
- `alembic/` migrations
- `frontend/` Next.js UI

## Environment Variables

Backend `.env`:

```bash
LIVEKIT_URL="wss://your-livekit-host"
LIVEKIT_API_KEY="your_api_key"
LIVEKIT_API_SECRET="your_api_secret"
REDIS_URL="redis://localhost:6379/0"
DATABASE_URL="postgresql+psycopg://user:password@localhost:5432/stranger"
JWT_SECRET="change-this-secret"
JWT_ALG="HS256"
ACCESS_TOKEN_EXPIRE_MINUTES="30"
REFRESH_TOKEN_EXPIRE_DAYS="30"
ROOT_URL="http://localhost:8000"
FRONTEND_URL="http://localhost:3000"
```

Frontend `frontend/.env.local`:

```bash
NEXT_PUBLIC_API_BASE_URL="http://localhost:8000"
```

## Install

```bash
uv sync
```

## Migrations

```bash
uv run alembic upgrade head
```

## Run

Backend:

```bash
uv run uvicorn app.main:app --reload --port 8000
```

Frontend:

```bash
cd frontend
npm install
npm run dev
```

## Core APIs

- `POST /auth/register`
- `POST /auth/login`
- `POST /auth/refresh`
- `POST /auth/logout`
- `GET /auth/me`

- `GET /profiles/me`
- `PUT /profiles/me`
- `GET /profiles/{user_id}`

- `POST /friends/requests`
- `GET /friends/requests`
- `POST /friends/requests/{id}/accept`
- `POST /friends/requests/{id}/reject`
- `POST /friends/requests/{id}/revoke`
- `GET /friends`

- `POST /blocks`
- `GET /blocks`
- `DELETE /blocks/{blocked_id}`

- `POST /reports`

- `POST /match/join`
- `GET /match/poll/{ticket}`
- `POST /match/leave`

## Notes

- Matchmaking requires authentication.
- Access tokens are short-lived; refresh tokens rotate per device.
- For production, add rate limits and email verification.
