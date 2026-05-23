from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models.role import Permission, Role
from app.models.user import User
from app.schemas.role import RoleCreateRequest


DEFAULT_ROLE_PERMISSIONS = {
    "Admin": ["manage_users", "manage_roles", "manage_documents", "use_rag"],
    "Financial Analyst": ["upload_documents", "view_documents", "use_rag"],
    "Auditor": ["view_documents", "use_rag"],
    "Client": ["view_documents", "use_rag"],
}


def get_or_create_permission(db: Session, name: str) -> Permission:
    """Fetch a permission by name or create it when it does not exist."""

    permission = db.query(Permission).filter(Permission.name == name).first()
    if permission:
        return permission
    permission = Permission(name=name)
    db.add(permission)
    db.flush()
    return permission


def create_role(db: Session, payload: RoleCreateRequest) -> Role:
    """Create a role and attach the requested permission names."""

    existing_role = db.query(Role).filter(Role.name == payload.name).first()
    if existing_role:
        raise HTTPException(status_code=400, detail="Role already exists")

    permissions = [get_or_create_permission(db, name) for name in payload.permissions]
    role = Role(name=payload.name, description=payload.description, permissions=permissions)
    db.add(role)
    db.commit()
    db.refresh(role)
    return role


def assign_role_to_user(db: Session, user_id: int, role_id: int) -> User:
    """Attach a role to a user if both records exist."""

    user = db.get(User, user_id)
    role = db.get(Role, role_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    if not role:
        raise HTTPException(status_code=404, detail="Role not found")
    if role not in user.roles:
        user.roles.append(role)
        db.commit()
        db.refresh(user)
    return user


def seed_default_roles(db: Session) -> None:
    """Create the assignment's four required roles on startup."""

    for role_name, permissions in DEFAULT_ROLE_PERMISSIONS.items():
        role = db.query(Role).filter(Role.name == role_name).first()
        if not role:
            role = Role(name=role_name, description=f"Default {role_name} role")
            db.add(role)
        role.permissions = [get_or_create_permission(db, name) for name in permissions]
    db.commit()


def assign_admin_to_users_without_roles(db: Session) -> None:
    """Give Admin access to existing users who do not have any role yet."""

    admin_role = db.query(Role).filter(Role.name == "Admin").first()
    if not admin_role:
        return

    users_without_roles = db.query(User).all()
    for user in users_without_roles:
        if not user.roles:
            user.roles.append(admin_role)
    db.commit()
