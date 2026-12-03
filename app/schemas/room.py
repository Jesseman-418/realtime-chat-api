from datetime import datetime

from pydantic import BaseModel, Field

from app.schemas.user import PublicUserResponse


class RoomCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    description: str | None = Field(None, max_length=500)


class RoomResponse(BaseModel):
    id: int
    name: str
    description: str | None
    owner_id: int
    created_at: datetime
    member_count: int = 0

    model_config = {"from_attributes": True}


class RoomDetailResponse(BaseModel):
    id: int
    name: str
    description: str | None
    owner_id: int
    created_at: datetime
    members: list[PublicUserResponse]

    model_config = {"from_attributes": True}
