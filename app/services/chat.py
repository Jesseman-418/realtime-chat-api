from fastapi import HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.message import Message
from app.models.room import Room, room_members
from app.models.user import User


# ── Room operations ──────────────────────────────────────────────────────────


def create_room(db: Session, name: str, description: str | None, owner: User) -> Room:
    """Create a new chat room and add the owner as the first member."""
    if db.query(Room).filter(Room.name == name).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A room with that name already exists",
        )
    room = Room(name=name, description=description, owner_id=owner.id)
    db.add(room)
    db.flush()

    # Owner auto-joins the room
    stmt = room_members.insert().values(user_id=owner.id, room_id=room.id)
    db.execute(stmt)
    db.commit()
    db.refresh(room)
    return room


def list_rooms(db: Session) -> list[dict]:
    """Return all rooms with their member counts."""
    rooms = db.query(Room).all()
    result = []
    for room in rooms:
        result.append({
            "id": room.id,
            "name": room.name,
            "description": room.description,
            "owner_id": room.owner_id,
            "created_at": room.created_at,
            "member_count": len(room.members),
        })
    return result


def get_room(db: Session, room_id: int) -> Room:
    """Get a room by ID. Raises 404 if not found."""
    room = db.query(Room).filter(Room.id == room_id).first()
    if not room:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Room not found",
        )
    return room


def join_room(db: Session, room_id: int, user: User) -> Room:
    """Add a user to a room. Raises 409 if already a member."""
    room = get_room(db, room_id)

    if user in room.members:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Already a member of this room",
        )

    stmt = room_members.insert().values(user_id=user.id, room_id=room.id)
    db.execute(stmt)
    db.commit()
    db.refresh(room)
    return room


def leave_room(db: Session, room_id: int, user: User) -> Room:
    """Remove a user from a room. Raises 400 if not a member or if owner tries to leave."""
    room = get_room(db, room_id)

    if user not in room.members:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Not a member of this room",
        )

    if room.owner_id == user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Room owner cannot leave. Transfer ownership or delete the room.",
        )

    stmt = (
        room_members.delete()
        .where(room_members.c.user_id == user.id)
        .where(room_members.c.room_id == room.id)
    )
    db.execute(stmt)
    db.commit()
    db.refresh(room)
    return room


def is_room_member(db: Session, room_id: int, user_id: int) -> bool:
    """Check whether a user is a member of a room."""
    row = (
        db.query(room_members)
        .filter(
            room_members.c.user_id == user_id,
            room_members.c.room_id == room_id,
        )
        .first()
    )
    return row is not None


# ── Message operations ───────────────────────────────────────────────────────


def create_message(db: Session, content: str, sender_id: int, room_id: int) -> Message:
    """Persist a new message in a room. Validates membership first."""
    if not is_room_member(db, room_id, sender_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Must be a room member to send messages",
        )
    message = Message(content=content, sender_id=sender_id, room_id=room_id)
    db.add(message)
    db.commit()
    db.refresh(message)
    return message


def get_messages(
    db: Session,
    room_id: int,
    page: int = 1,
    limit: int = 50,
    search: str | None = None,
) -> dict:
    """
    Retrieve paginated messages for a room, ordered newest-first.
    Optionally filter by a search term in message content.
    """
    # Ensure room exists
    get_room(db, room_id)

    query = db.query(Message).filter(Message.room_id == room_id)

    if search:
        query = query.filter(Message.content.ilike(f"%{search}%"))

    total = query.count()
    messages = (
        query.order_by(Message.created_at.desc())
        .offset((page - 1) * limit)
        .limit(limit)
        .all()
    )

    return {
        "messages": list(reversed(messages)),  # Return in chronological order
        "total": total,
        "page": page,
        "limit": limit,
        "has_next": (page * limit) < total,
    }
