
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.core.config import settings


app = FastAPI(
    title=settings.APP_NAME,
    debug=settings.APP_DEBUG,
)


app.mount(
    "/static",
    StaticFiles(directory="app/static"),
    name="static",
)


@app.get("/")
def home():
    return {
        "success": True,
        "message": "Daily Work Analyzer API is running",
        "environment": settings.APP_ENV,
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy"
    }
