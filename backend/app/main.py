from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routers.staff_management import router as staff_management_router
from app.api.routers.staff_invitations import router as staff_invitations_router
from app.api.routers.auth import router as auth_router
from app.api.routers.attendance import router as attendance_router
from app.api.routers.academy import router as academy_router
from app.api.routers.organization import router as organization_router
from app.api.routers.extra_training import router as extra_training_router
from app.api.routers.health import router as health_router
from app.core.config import settings



def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.APP_TITLE,
        version="0.1.0",
        description="Backend для платформы спортивных школ и секций",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.get_cors_origins(),
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(health_router)
    app.include_router(auth_router)
    app.include_router(staff_invitations_router)
    app.include_router(staff_management_router)
    app.include_router(organization_router)
    app.include_router(academy_router)
    app.include_router(extra_training_router)
    app.include_router(attendance_router)

    return app


app = create_app()
