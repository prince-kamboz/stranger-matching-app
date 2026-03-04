from .health import router as health_router
from .matchmaking import router as matchmaking_router
from .auth import router as auth_router
from .profiles import router as profiles_router
from .friends import router as friends_router
from .blocks import router as blocks_router
from .reports import router as reports_router
from .connections import router as connections_router

__all__ = [
    "health_router",
    "matchmaking_router",
    "auth_router",
    "profiles_router",
    "friends_router",
    "blocks_router",
    "reports_router",
    "connections_router",
]
