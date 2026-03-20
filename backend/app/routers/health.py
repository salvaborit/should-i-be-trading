from fastapi import APIRouter

router = APIRouter()


@router.get("/api/health")
async def health_check():
    return {
        "status": "ok",
        "cache_age_seconds": 0,
        "data_sources": {
            "yfinance": True,
            "fred": True,
            "finnhub": True,
        },
    }
