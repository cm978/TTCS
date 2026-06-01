from fastapi import APIRouter

from app.api.v1 import acceptance, auth, health, projects, tasks, teams

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(teams.router, prefix="/teams", tags=["teams"])
api_router.include_router(projects.router, tags=["projects"])
api_router.include_router(tasks.router, tags=["tasks"])
api_router.include_router(acceptance.router, tags=["acceptance"])
