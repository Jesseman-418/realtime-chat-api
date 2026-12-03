from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field

from app.schemas.user import PublicUserResponse


class MessageCreate(BaseModel):
    content: str = Field(..., min_length=1, max_length=5000)


class MessageResponse(BaseModel):
    id: int
    content: str
    sender: PublicUserResponse
    room_id: int
    created_at: datetime

    model_config = {"from_attributes": True}


class MessageListResponse(BaseModel):
    messages: list[MessageResponse]
    total: int
    page: int
    limit: int
    has_next: bool


class WebSocketEventType(str, Enum):
    MESSAGE = "message"
    TYPING = "typing"
    STOP_TYPING = "stop_typing"
    USER_JOINED = "user_joined"
    USER_LEFT = "user_left"
    ONLINE_USERS = "online_users"


class WebSocketMessage(BaseModel):
    """Schema for messages sent/received over WebSocket."""
    type: WebSocketEventType
    data: dict = Field(default_factory=dict)
