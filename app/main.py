"""
Grid Futures Trader - Main FastAPI Application
"""
import asyncio
import json
from contextlib import asynccontextmanager
from datetime import datetime
from typing import AsyncGenerator, List

import structlog
import uvicorn
from fastapi import (
    Depends,
    FastAPI,
    HTTPException,
    Request,
    WebSocket,
    WebSocketDisconnect,
)
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from .config.database import get_db
from .infrastructure.persistence.models.strategy import Strategy

from .config.database import create_tables

# Import new architecture components
from .config.settings import get_settings

# Import models to register them with SQLAlchemy
from .infrastructure.persistence import models as _  # noqa: F401
from .presentation.api.v1 import api_v1_router

# Configure structured logging
structlog.configure(
    processors=[
        structlog.stdlib.filter_by_level,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        structlog.processors.UnicodeDecoder(),
        structlog.processors.JSONRenderer(),
    ],
    context_class=dict,
    logger_factory=structlog.stdlib.LoggerFactory(),
    wrapper_class=structlog.stdlib.BoundLogger,
    cache_logger_on_first_use=True,
)

logger = structlog.get_logger(__name__)

# Get application settings
settings = get_settings()


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncGenerator[None, None]:
    """Application lifespan manager"""
    logger.info("Starting Grid Futures Trader application")

    try:
        # Initialize database
        await create_tables()
        logger.info("Database tables created/verified")

        # Initialize other services here
        logger.info("Application startup completed")

        yield

    except Exception as e:
        logger.error("Failed to start application", error=str(e))
        raise
    finally:
        # Cleanup
        logger.info("Application shutdown completed")


# Initialize FastAPI app
app = FastAPI(
    title=settings.app_name,
    description="Automated Grid Trading Application for BingX Futures",
    version=settings.app_version,
    debug=settings.debug,
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    lifespan=lifespan,
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files
app.mount(
    "/static",
    StaticFiles(directory="app/presentation/web/static"),
    name="static"
)

# Initialize Jinja2 templates


def strftime_filter(date, fmt=None):
    """
    Convert a datetime or ISO format string to a formatted string.
    
    Args:
        date: datetime object or ISO format string
        fmt: Optional format string (default: '%Y-%m-%d %H:%M:%S')
    Returns:
        Formatted date string
    """
    from datetime import datetime

    if not date:
        return ""
        
    if fmt is None:
        fmt = '%Y-%m-%d %H:%M:%S'
        
    # If date is already a string, try to parse it
    if isinstance(date, str):
        try:
            date = datetime.fromisoformat(date.replace('Z', '+00:00'))
        except ValueError:
            return date
            
    # Now we should have a datetime object
    try:
        return date.strftime(fmt)
    except AttributeError:
        return str(date)


templates = Jinja2Templates(directory="app/presentation/web/templates")
templates.env.filters["strftime"] = strftime_filter

# Include API routers
app.include_router(api_v1_router)


# Routes
@app.get("/", response_class=HTMLResponse, name="dashboard")
async def dashboard(request: Request) -> Response:
    """Main dashboard page"""
    return templates.TemplateResponse("dashboard.html", {"request": request})


@app.get("/strategies", response_class=HTMLResponse, name="strategy_list")
async def strategies_list(request: Request) -> Response:
    """Strategies list page"""
    return templates.TemplateResponse(
        "strategy_list.html", {"request": request}
    )


@app.get(
    "/strategies/create/{strategy_id:int}",
    response_class=HTMLResponse,
    name="strategy_creator_edit"
)
async def edit_strategy(
    request: Request,
    strategy_id: int,
    db: AsyncSession = Depends(get_db)
) -> Response:
    """Strategy editor page"""
    query = select(Strategy).where(Strategy.id == strategy_id)
    result = await db.execute(query)
    strategy = result.scalar_one_or_none()
    if not strategy:
        raise HTTPException(status_code=404, detail="Strategy not found")
    
    return templates.TemplateResponse(
        "strategy_creator.html",
        {"request": request, "strategy": strategy.to_dict()}
    )


@app.get(
    "/strategies/create",
    response_class=HTMLResponse,
    name="strategy_creator"
)
async def create_strategy(
    request: Request
) -> Response:
    """Strategy creator page for new strategies"""
    return templates.TemplateResponse(
        "strategy_creator.html",
        {"request": request, "strategy": None}
    )


@app.get(
    "/strategies/{strategy_id}",
    response_class=HTMLResponse,
    name="strategy_details"
)
async def strategy_detail(
    request: Request,
    strategy_id: int,
    db: AsyncSession = Depends(get_db)
) -> Response:
    """Strategy detail page"""
    # Get strategy from database
    result = await db.execute(
        select(Strategy).where(Strategy.id == strategy_id)
    )
    strategy = result.scalar_one_or_none()

    if not strategy:
        raise HTTPException(status_code=404, detail="Strategy not found")

    return templates.TemplateResponse(
        "strategy_details.html",
        {"request": request, "strategy": strategy.to_dict()}
    )


@app.get("/stats", response_class=HTMLResponse, name="statistics")
async def statistics(request: Request) -> Response:
    """Statistics page"""
    return templates.TemplateResponse("statistics.html", {"request": request})


@app.get("/transactions", response_class=HTMLResponse, name="transactions")
async def transactions(request: Request) -> Response:
    """Transactions history page"""
    return templates.TemplateResponse(
        "transactions.html", {"request": request}
    )


@app.get("/logs", response_class=HTMLResponse, name="logs")
async def logs(request: Request) -> Response:
    """System logs page"""
    return templates.TemplateResponse("logs.html", {"request": request})


@app.get("/test", response_class=HTMLResponse)
async def test_page(request: Request) -> Response:
    """Test page to check for redirects"""
    return templates.TemplateResponse(
        "test.html",
        {"request": request, "timestamp": datetime.now().isoformat()}
    )


# Legacy API endpoints - moved to dedicated routers
# All API endpoints are now in /app/api/v1/ modules


# WebSocket connection manager
class ConnectionManager:
    def __init__(self) -> None:
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket) -> None:
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket) -> None:
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)

    async def send_personal_message(
        self, message: str, websocket: WebSocket
    ) -> None:
        try:
            await websocket.send_text(message)
        except WebSocketDisconnect:
            self.disconnect(websocket)
        except Exception as e:
            logger.error("Error sending message", error=str(e))
            self.disconnect(websocket)

    async def broadcast(self, message: str) -> None:
        disconnected = []
        for connection in self.active_connections:
            try:
                await connection.send_text(message)
            except WebSocketDisconnect:
                disconnected.append(connection)
            except Exception as e:
                logger.error("Error broadcasting message", error=str(e))
                disconnected.append(connection)

        # Remove disconnected connections
        for connection in disconnected:
            self.disconnect(connection)


manager = ConnectionManager()


@app.websocket("/ws/stream")
async def websocket_endpoint(websocket: WebSocket) -> None:
    """WebSocket endpoint for real-time data streaming"""
    await manager.connect(websocket)

    try:
        # Send initial connection message
        await manager.send_personal_message(
            json.dumps(
                {
                    "type": "connection",
                    "status": "connected",
                    "timestamp": datetime.now().isoformat(),
                    "message": "WebSocket connection established",
                }
            ),
            websocket,
        )

        # Start background task to send periodic updates
        async def send_periodic_updates() -> None:
            while websocket in manager.active_connections:
                try:
                    # Send market data update
                    market_update = {
                        "type": "market_data",
                        "timestamp": datetime.now().isoformat(),
                        "data": {
                                "BTC/USDT": {
                                    "price": 42150.50
                                    + (datetime.now().second % 10 - 5) * 10,
                                    "change_24h": 2.45,
                                    "volume": 1234567.89,
                                },
                                "ETH/USDT": {
                                    "price": 2567.80
                                    + (datetime.now().second % 8 - 4) * 5,
                                    "change_24h": 1.23,
                                    "volume": 987654.32,
                                },
                            },
                    }
                    await manager.send_personal_message(
                        json.dumps(market_update), websocket
                    )

                    # Send strategy update every 10 seconds
                    if datetime.now().second % 10 == 0:
                        strategy_update = {
                            "type": "strategy_update",
                            "timestamp": datetime.now().isoformat(),
                            "data": {
                                "active_strategies": 3,
                                "total_pnl_24h": 156.78,
                                "active_orders": 12,
                            },
                        }
                        await manager.send_personal_message(
                            json.dumps(strategy_update), websocket
                        )

                    await asyncio.sleep(2)  # Update every 2 seconds
                except WebSocketDisconnect:
                    break
                except Exception:
                    logger.error("Error in periodic updates")
                    break

        # Start the background task
        update_task = asyncio.create_task(send_periodic_updates())

        # Listen for incoming messages
        while True:
            try:
                data = await websocket.receive_text()
                message = json.loads(data)

                # Handle different message types
                if message.get("type") == "ping":
                    await manager.send_personal_message(
                        json.dumps({
                            "type": "pong",
                            "timestamp": datetime.now().isoformat()
                        }),
                        websocket,
                    )
                elif message.get("type") == "subscribe":
                    # Handle subscription requests
                    response = {
                        "type": "subscription_confirmed",
                        "channel": message.get("channel"),
                        "timestamp": datetime.now().isoformat(),
                    }
                    await manager.send_personal_message(
                        json.dumps(response), websocket
                    )

            except WebSocketDisconnect:
                manager.disconnect(websocket)
                logger.info("WebSocket disconnected")
                break
            except Exception as e:
                logger.error("WebSocket error", error=str(e))
                try:
                    await websocket.send_text(
                        json.dumps(
                            {
                                "type": "error",
                                "message": "Internal server error",
                                "timestamp": datetime.now().isoformat(),
                            }
                        )
                    )
                except Exception:
                    logger.error("Failed to send error message to WebSocket")
                    break

    except WebSocketDisconnect:
        pass
    finally:
        # Cancel the update task if it exists
        try:
            if "update_task" in locals() and update_task:
                update_task.cancel()
        except NameError:
            pass
        manager.disconnect(websocket)


if __name__ == "__main__":
    uvicorn.run("app.main:app", host="127.0.0.1", port=8000, reload=True)
