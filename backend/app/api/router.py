from fastapi import APIRouter

from app.api import alerts, auth, datasets, reports, schedules

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(datasets.router)
api_router.include_router(reports.router)
api_router.include_router(schedules.router)
api_router.include_router(alerts.router)


@api_router.get("/health", tags=["meta"])
def health() -> dict[str, str]:
    return {"status": "ok"}
