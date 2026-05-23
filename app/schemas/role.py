from pydantic import BaseModel, Field


class RoleCreateRequest(BaseModel):
    """Input used by an admin to create a role and attach permissions."""

    name: str = Field(min_length=2, max_length=100)
    description: str | None = None
    permissions: list[str] = []


class RoleResponse(BaseModel):
    """Role data returned by RBAC APIs."""

    id: int
    name: str
    description: str | None = None
    permissions: list[str] = []

    model_config = {"from_attributes": True}
