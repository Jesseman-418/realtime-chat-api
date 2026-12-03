import json
import logging

from fastapi import APIRouter, Depends, Query, WebSocket, WebSocketDisconnect
from sqlalchemy.orm import Session

from app.database import get_db, SessionLocal
from app.models.user import User
from app.schemas.message import MessageCreate, MessageListResponse, MessageResponse
from app.services.auth import decode_access_token, get_current_user
from app.services.chat import create_message, get_messages, get_room, is_room_member
from app.websocket.manager import manager

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Messages"])


@router.get("/rooms/{room_id}/messages", response_model=MessageListResponse)
def get_room_messages(
    room_id: int,
    page: int = Query(1, ge=1),
    limit: int = Query(50, ge=1, le=100),
    search: str | None = Query(None),
    db: Session = Depends(get_db),
):
    """
    Retrieve paginated message history for a room.
    Messages are returned in chronological order (oldest first within the page).
    Supports optional case-insensitive message search via the `search` query parameter.
    """
    return get_messages(db, room_id, page=page, limit=limit, search=search)


@router.post("/rooms/{room_id}/messages", response_model=MessageResponse, status_code=201)
async def send_message(
    room_id: int,
    body: MessageCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Send a message to a room via REST. The message is persisted and
    broadcast to all connected WebSocket clients in the room.
    """
    message = create_message(db, body.content, current_user.id, room_id)

    # Broadcast to WebSocket clients
    await manager.broadcast_message(
        room_id,
        {
            "id": message.id,
            "content": message.content,
            "sender": {
                "id": message.sender.id,
                "username": message.sender.username,
                "email": message.sender.email,
                "created_at": message.sender.created_at.isoformat(),
            },
            "room_id": message.room_id,
            "created_at": message.created_at.isoformat(),
        },
    )

    return MessageResponse.model_validate(message)


@router.websocket("/ws/{room_id}")
async def websocket_endpoint(websocket: WebSocket, room_id: int):
    """
    WebSocket endpoint for real-time chat in a room.

    Connection requires a JWT token passed as a query parameter: ?token=<jwt>

    Supported incoming message types:
        - {"type": "message", "data": {"content": "Hello!"}}
        - {"type": "typing", "data": {}}
        - {"type": "stop_typing", "data": {}}

    The server broadcasts:
        - message: new chat messages
        - typing / stop_typing: typing indicators
        - user_joined / user_left: presence events
        - online_users: list of currently connected users (sent on connect)
    """
    # Authenticate via query parameter
    token = websocket.query_params.get("token")
    if not token:
        await websocket.close(code=4001, reason="Missing authentication token")
        return

    try:
        user_id = decode_access_token(token)
    except Exception:
        await websocket.close(code=4001, reason="Invalid authentication token")
        return

    # Look up user and validate room membership
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            await websocket.close(code=4001, reason="User not found")
            return

        get_room(db, room_id)  # Raises 404 if room doesn't exist

        if not is_room_member(db, room_id, user_id):
            await websocket.close(code=4003, reason="Not a member of this room")
            return

        username = user.username
    finally:
        db.close()

    # Register connection
    await manager.connect(websocket, room_id, user_id, username)

    try:
        while True:
            raw = await websocket.receive_text()

            try:
                data = json.loads(raw)
            except json.JSONDecodeError:
                await websocket.send_text(
                    json.dumps({"type": "error", "data": {"message": "Invalid JSON"}})
                )
                continue

            msg_type = data.get("type")
            msg_data = data.get("data", {})

            if msg_type == "message":
                content = msg_data.get("content", "").strip()
                if not content:
                    continue

                # Persist message
                db = SessionLocal()
                try:
                    message = create_message(db, content, user_id, room_id)
                    message_payload = {
                        "id": message.id,
                        "content": message.content,
                        "sender": {
                            "id": message.sender.id,
                            "username": message.sender.username,
                            "email": message.sender.email,
                            "created_at": message.sender.created_at.isoformat(),
                        },
                        "room_id": message.room_id,
                        "created_at": message.created_at.isoformat(),
                    }
                finally:
                    db.close()

                await manager.broadcast_message(room_id, message_payload)

            elif msg_type == "typing":
                await manager.broadcast_typing(room_id, user_id, username, True)

            elif msg_type == "stop_typing":
                await manager.broadcast_typing(room_id, user_id, username, False)

            else:
                await websocket.send_text(
                    json.dumps(
                        {"type": "error", "data": {"message": f"Unknown type: {msg_type}"}}
                    )
                )

    except WebSocketDisconnect:
        await manager.disconnect(websocket, room_id, user_id, username)
    except Exception as e:
        logger.exception(f"WebSocket error for user {username} in room {room_id}: {e}")
        await manager.disconnect(websocket, room_id, user_id, username)
