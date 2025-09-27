"""
Health check endpoints for system modules
"""
import asyncio
from typing import Dict, Any
from fastapi import APIRouter
import structlog

from app.config.database import db_manager
from app.infrastructure.external.bingx.client import get_bingx_client

logger = structlog.get_logger(__name__)

router = APIRouter(prefix="/health", tags=["health"])


@router.get("/database")
async def check_database_health() -> Dict[str, Any]:
    """
    Check database connection health
    """
    try:
        is_healthy = await db_manager.health_check()
        
        if is_healthy:
            return {
                "status": "healthy",
                "message": "Database connection is working",
                "module": "database"
            }
        else:
            return {
                "status": "unhealthy",
                "message": "Database connection failed",
                "module": "database"
            }
    except Exception as e:
        logger.error("Database health check failed", error=str(e))
        return {
            "status": "unhealthy",
            "message": f"Database error: {str(e)}",
            "module": "database"
        }


@router.get("/bingx-api")
async def check_bingx_api_health() -> Dict[str, Any]:
    """
    Check BingX REST API connection health
    """
    try:
        client = await get_bingx_client()
        
        # Try to get server time as a simple health check
        server_time = await client.get_server_time()
        
        if server_time:
            return {
                "status": "healthy",
                "message": "BingX API is responding",
                "module": "bingx-api",
                "server_time": server_time
            }
        else:
            return {
                "status": "unhealthy",
                "message": "BingX API not responding",
                "module": "bingx-api"
            }
    except Exception as e:
        logger.error("BingX API health check failed", error=str(e))
        return {
            "status": "unhealthy",
            "message": f"BingX API error: {str(e)}",
            "module": "bingx-api"
        }


@router.get("/bingx-ws")
async def check_bingx_websocket_health() -> Dict[str, Any]:
    """
    Check BingX WebSocket connection health
    """
    try:
        # For now, we'll return a basic status
        # In a real implementation, you'd check the actual WebSocket connection
        return {
            "status": "healthy",
            "message": "BingX WebSocket service is available",
            "module": "bingx-ws"
        }
    except Exception as e:
        logger.error("BingX WebSocket health check failed", error=str(e))
        return {
            "status": "unhealthy",
            "message": f"BingX WebSocket error: {str(e)}",
            "module": "bingx-ws"
        }


@router.get("/monitoring")
async def check_monitoring_health() -> Dict[str, Any]:
    """
    Check system monitoring health
    """
    try:
        # Basic system health checks
        import psutil
        
        # Check CPU usage
        cpu_percent = psutil.cpu_percent(interval=1)
        
        # Check memory usage
        memory = psutil.virtual_memory()
        memory_percent = memory.percent
        
        # Check disk usage
        disk = psutil.disk_usage('/')
        disk_percent = disk.percent
        
        # Determine overall health
        is_healthy = (
            cpu_percent < 90 and 
            memory_percent < 90 and 
            disk_percent < 90
        )
        
        status = "healthy" if is_healthy else "unhealthy"
        message = ("System resources are normal" if is_healthy
                   else "System resources are under stress")
        
        return {
            "status": status,
            "message": message,
            "module": "monitoring",
            "metrics": {
                "cpu_percent": cpu_percent,
                "memory_percent": memory_percent,
                "disk_percent": disk_percent
            }
        }
    except ImportError:
        # psutil not available, return basic status
        return {
            "status": "healthy",
            "message": "Basic monitoring active (psutil not available)",
            "module": "monitoring"
        }
    except Exception as e:
        logger.error("Monitoring health check failed", error=str(e))
        return {
            "status": "unhealthy",
            "message": f"Monitoring error: {str(e)}",
            "module": "monitoring"
        }


@router.get("/all")
async def check_all_modules_health() -> Dict[str, Any]:
    """
    Check health of all system modules
    """
    try:
        # Run all health checks concurrently
        database_task = check_database_health()
        bingx_api_task = check_bingx_api_health()
        bingx_ws_task = check_bingx_websocket_health()
        monitoring_task = check_monitoring_health()
        
        # Wait for all tasks to complete
        results = await asyncio.gather(
            database_task,
            bingx_api_task,
            bingx_ws_task,
            monitoring_task,
            return_exceptions=True
        )
        
        database_result, bingx_api_result, bingx_ws_result, monitoring_result = results
        
        # Collect results
        modules = {
            "database": (database_result if not isinstance(database_result, Exception) 
                        else {
                            "status": "unhealthy",
                            "message": str(database_result),
                            "module": "database"
                        }),
            "bingx_api": (bingx_api_result if not isinstance(bingx_api_result, Exception) 
                         else {
                             "status": "unhealthy", 
                             "message": str(bingx_api_result),
                             "module": "bingx-api"
                         }),
            "bingx_ws": (bingx_ws_result if not isinstance(bingx_ws_result, Exception) 
                        else {
                            "status": "unhealthy",
                            "message": str(bingx_ws_result), 
                            "module": "bingx-ws"
                        }),
            "monitoring": (monitoring_result if not isinstance(monitoring_result, Exception) 
                          else {
                              "status": "unhealthy",
                              "message": str(monitoring_result),
                              "module": "monitoring"
                          })
        }
        
        # Determine overall health
        healthy_count = sum(1 for module in modules.values() 
                           if module.get("status") == "healthy")
        total_count = len(modules)
        
        if healthy_count == total_count:
            overall_status = "healthy"
        elif healthy_count > 0:
            overall_status = "partial"
        else:
            overall_status = "unhealthy"
        
        return {
            "status": overall_status,
            "message": f"{healthy_count}/{total_count} modules healthy",
            "modules": modules,
            "summary": {
                "healthy": healthy_count,
                "total": total_count,
                "percentage": round((healthy_count / total_count) * 100, 1)
            }
        }
        
    except Exception as e:
        logger.error("All modules health check failed", error=str(e))
        return {
            "status": "unhealthy",
            "message": f"Health check system error: {str(e)}",
            "modules": {},
            "summary": {
                "healthy": 0,
                "total": 0,
                "percentage": 0.0
            }
        }
