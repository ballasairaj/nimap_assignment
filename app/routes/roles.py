from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.auth.dependencies import require_roles
from app.config.database import get_db
from app.models.user import User
from app.schemas.role import RoleCreateRequest, RoleResponse
from app.services.role_service import create_role


router = APIRouter(prefix="/roles", tags=["Roles"])


def serialize_role(role) -> RoleResponse:
    """Convert a SQLAlchemy role model into an API-friendly response."""

    return RoleResponse(
        id=role.id,
        name=role.name,
        description=role.description,
        permissions=[permission.name for permission in role.permissions],
    )


@router.post("/create", response_model=RoleResponse)
def create_new_role(
    payload: RoleCreateRequest,
    db: Session = Depends(get_db),
    _current_user: User = Depends(require_roles("Admin")),
):
    """Create a new RBAC role. Admin access is required."""

    role = create_role(db, payload)
    return serialize_role(role)
