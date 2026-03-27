from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.schemas.room import RoomCreate, RoomResponse, RoomDetailResponse
from app.services.auth import get_current_user
from app.services.chat import create_room, get_room, join_room, leave_room, list_rooms

router = APIRouter(prefix="/rooms", tags=["Rooms"])


@router.get("", response_model=list[RoomResponse])
def get_rooms(db: Session = Depends(get_db)):
    """List all available chat rooms."""
    return list_rooms(db)


@router.post("", response_model=RoomDetailResponse, status_code=201)
def create_new_room(
    body: RoomCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Create a new chat room. The creator is automatically added as a member."""
    room = create_room(db, body.name, body.description, current_user)
    return RoomDetailResponse.model_validate(room)


@router.get("/{room_id}", response_model=RoomDetailResponse)
def get_room_detail(room_id: int, db: Session = Depends(get_db)):
    """Get detailed information about a room including its members."""
    room = get_room(db, room_id)
    return RoomDetailResponse.model_validate(room)


@router.post("/{room_id}/join", response_model=RoomDetailResponse)
def join_chat_room(
    room_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Join an existing chat room."""
    room = join_room(db, room_id, current_user)
    return RoomDetailResponse.model_validate(room)


@router.post("/{room_id}/leave", response_model=RoomDetailResponse)
def leave_chat_room(
    room_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Leave a chat room. Room owners cannot leave their own room."""
    room = leave_room(db, room_id, current_user)
    return RoomDetailResponse.model_validate(room)
