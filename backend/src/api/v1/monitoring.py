from fastapi import APIRouter
from fastapi.responses import JSONResponse
import time

router = APIRouter()


@router.get("/health")
async def service_health():
    return JSONResponse({
        "status": "healthy",
        "timestamp": time.time()
    })


@router.get("/metrics")
async def service_metrics():
    return JSONResponse({
        "uptime_seconds": 0,
        "requests_total": 0,
        "errors_total": 0
    })
