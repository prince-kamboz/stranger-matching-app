import os

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.controllers import (
    auth_router,
    blocks_router,
    connections_router,
    friends_router,
    health_router,
    matchmaking_router,
    profiles_router,
    reports_router,
)
from app.controllers import matchmaking

load_dotenv()

FRONTEND_URL = os.getenv("FRONTEND_URL", "")
FRONTEND_URLS = [
    url.strip()
    for url in FRONTEND_URL.split(",")
    if url.strip()
]

app = FastAPI(title="Stranger Matching App", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=FRONTEND_URLS or ["*"],
    allow_origin_regex=r"https://.*\.ngrok-free\.app" if not FRONTEND_URLS else None,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["*"],
    allow_credentials=bool(FRONTEND_URLS),
)

app.include_router(health_router)
app.include_router(matchmaking_router)
app.include_router(auth_router)
app.include_router(profiles_router)
app.include_router(friends_router)
app.include_router(blocks_router)
app.include_router(reports_router)
app.include_router(connections_router)


@app.on_event("startup")
async def _startup() -> None:
    await matchmaking.startup()


@app.on_event("shutdown")
async def _shutdown() -> None:
    await matchmaking.shutdown()
