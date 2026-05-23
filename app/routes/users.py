from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.auth.dependencies import require_roles
from app.config.database import get_db
from app.models.user import User
from app.schemas.user import AssignRoleRequest
from app.services.role_service import assign_role_to_user


router = APIRouter(prefix="/users", tags=["Users"])


@router.post("/assign-role")
def assign_role(
    payload: AssignRoleRequest,
    db: Session = Depends(get_db),
    _current_user: User = Depends(require_roles("Admin")),
):
    """Assign an existing role to a user."""

    user = assign_role_to_user(db, payload.user_id, payload.role_id)
    return {"message": "Role assigned successfully", "user_id": user.id}


@router.get("/{id}/roles")
def get_user_roles(
    id: int,
    db: Session = Depends(get_db),
    _current_user: User = Depends(require_roles("Admin")),
):
    """Return role names assigned to a user."""

    user = db.get(User, id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return {"user_id": user.id, "roles": [role.name for role in user.roles]}


@router.get("/{id}/permissions")
def get_user_permissions(
    id: int,
    db: Session = Depends(get_db),
    _current_user: User = Depends(require_roles("Admin")),
):
    """Return unique permission names available through the user's roles."""

    user = db.get(User, id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    permissions = {
        permission.name
        for role in user.roles
        for permission in role.permissions
    }
    return {"user_id": user.id, "permissions": sorted(permissions)}
