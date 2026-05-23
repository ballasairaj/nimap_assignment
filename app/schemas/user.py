from pydantic import BaseModel, EmailStr


class UserResponse(BaseModel):
    """Public user information returned by APIs."""

    id: int
    email: EmailStr
    full_name: str
    is_active: bool

    model_config = {"from_attributes": True}


class AssignRoleRequest(BaseModel):
    """Request body used to assign a role to a user."""

    user_id: int
    role_id: int
