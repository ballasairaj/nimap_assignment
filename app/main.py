from fastapi import FastAPI

from app.config.database import SessionLocal, create_tables
from app.config.settings import settings
from app.routes import auth, documents, rag, roles, users
from app.services.role_service import assign_admin_to_users_without_roles, seed_default_roles
from app.utils.exceptions import register_exception_handlers


app = FastAPI(title=settings.app_name)


@app.on_event("startup")
def startup_event():
    """Create tables and seed default RBAC roles when the app starts."""

    create_tables()
    db = SessionLocal()
    try:
        seed_default_roles(db)
        assign_admin_to_users_without_roles(db)
    finally:
        db.close()


@app.get("/")
def health_check():
    """Simple health check for browser or deployment checks."""

    return {"message": "Financial Document Management System API is running"}


app.include_router(auth.router)
app.include_router(documents.router)
app.include_router(roles.router)
app.include_router(users.router)
app.include_router(rag.router)
register_exception_handlers(app)
