"""
Main API v1 router
"""
from typing import Dict, Any
from fastapi import APIRouter

from . import exchange, stats, strategies, health

# Create main v1 router
router = APIRouter(prefix="/api/v1")

# Include sub-routers (bez dodatkowych prefixów, bo routery już mają swoje)
router.include_router(strategies.router)
router.include_router(stats.router)
router.include_router(exchange.router)
router.include_router(health.router)


# Health check endpoint
@router.get("/health")
async def health_check() -> Dict[str, Any]:
    """
    API health check

    Returns API status and version information.
    """
    return {
        "status": "healthy",
        "version": "1.0.0",
        "api": "Grid Futures Trader API",
        "endpoints": {
            "strategies": "/api/v1/strategies",
            "stats": "/api/v1/stats",
            "exchange": "/api/v1/exchange",
        },
    }
