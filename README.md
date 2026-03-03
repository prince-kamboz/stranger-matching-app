# Stranger Matching App

A minimal Omegle-style video chat app built with FastAPI, Redis, LiveKit, and Next.js. It pairs two users at a time, issues LiveKit access tokens, and provides a modern UI with Start/Next/Leave controls. No database required.

## Features

- 1:1 random matching (FIFO queue)
- LiveKit-powered audio/video
- Redis-backed waiting queue + active sessions
- Next.js UI with Start / Next / Leave
- API-only backend with simple JSON endpoints

## Tech Stack

- Backend: FastAPI, LiveKit Server API, Redis
- Frontend: Next.js, livekit-client
- Transport: HTTPS/WSS

## Project Structure

- `app/main.py` FastAPI backend
- `frontend/` Next.js app
- `.env` backend environment configuration
- `frontend/.env.local` frontend environment configuration

## Prerequisites

- Python 3.12+
- Node 18+
- Redis (local or hosted)
- LiveKit Cloud or self-hosted LiveKit

## Environment Variables

Backend `.env`:

```bash
LIVEKIT_URL="wss://your-livekit-host"
LIVEKIT_API_KEY="your_api_key"
LIVEKIT_API_SECRET="your_api_secret"
REDIS_URL="redis://localhost:6379/0"
ROOT_URL="http://localhost:8000"
FRONTEND_URL="http://localhost:3000"
```

Frontend `frontend/.env.local`:

```bash
NEXT_PUBLIC_API_BASE_URL="http://localhost:8000"
```

## Local Development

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

Open `http://localhost:3000` in two tabs and click Start to match.

## Ngrok Setup

If you want to expose both frontend and backend:

```bash
ngrok http 3000
ngrok http 8000
```

Set `NEXT_PUBLIC_API_BASE_URL` to the backend ngrok URL:

```bash
NEXT_PUBLIC_API_BASE_URL="https://<backend-ngrok>.ngrok-free.app"
```

Set `FRONTEND_URL` to the frontend ngrok origin for CORS:

```bash
FRONTEND_URL="https://<frontend-ngrok>.ngrok-free.app"
```

Restart the backend after changing `.env`.

## API Endpoints

- `GET /health` Basic health check
- `POST /join` Join the waiting queue or match immediately
- `GET /poll/{ticket}` Poll for match if waiting
- `POST /leave` Leave queue or active session

### `POST /join`

Request body:

```json
{
  "user_id": "optional-client-id",
  "name": "optional display name"
}
```

Response (waiting):

```json
{
  "status": "waiting",
  "ticket": "...",
  "livekit_url": "wss://..."
}
```

Response (matched):

```json
{
  "status": "matched",
  "ticket": "...",
  "session_id": "session-...",
  "room": "room-...",
  "token": "...",
  "peer_user_id": "...",
  "peer_name": "...",
  "livekit_url": "wss://..."
}
```

### `GET /poll/{ticket}`

Returns `matched` when a partner is available, otherwise `waiting`.

### `POST /leave`

Cancels a waiting ticket or removes you from the active room.

## How Matching Works

1. First user joins and is placed into the Redis waiting queue.
2. Second user joins and is paired immediately with the first.
3. A LiveKit room is created and tokens are issued for both users.
4. The first user receives the match via `/poll/{ticket}`.

## Troubleshooting

- **404 on `/join`**: You are calling the frontend URL. Use the backend base URL.
- **CORS errors**: Make sure `FRONTEND_URL` matches your frontend origin and restart backend.
- **No audio**: Ensure mic permissions are granted and the browser allows autoplay.

## Notes

- Redis state is preserved across server restarts until TTL expiry.
- This app is for demos/testing; add auth/rate-limits for production.
