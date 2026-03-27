import json
import logging
from dataclasses import dataclass, field

from fastapi import WebSocket

logger = logging.getLogger(__name__)


@dataclass
class ConnectionManager:
    """
    Manages WebSocket connections organized by chat room.

    Tracks active connections and online users per room, enabling
    real-time message broadcasting, typing indicators, and presence updates.
    """

    # room_id -> list of (websocket, user_id, username)
    _rooms: dict[int, list[tuple[WebSocket, int, str]]] = field(default_factory=dict)

    async def connect(
        self, websocket: WebSocket, room_id: int, user_id: int, username: str
    ) -> None:
        """Accept a WebSocket connection and register it to a room."""
        await websocket.accept()

        if room_id not in self._rooms:
            self._rooms[room_id] = []

        self._rooms[room_id].append((websocket, user_id, username))
        logger.info(f"User {username} (id={user_id}) connected to room {room_id}")

        # Notify room that a user joined
        await self.broadcast(
            room_id,
            {
                "type": "user_joined",
                "data": {"user_id": user_id, "username": username},
            },
            exclude_user=user_id,
        )

        # Send current online users to the newly connected client
        online_users = self.get_online_users(room_id)
        await websocket.send_text(
            json.dumps({"type": "online_users", "data": {"users": online_users}})
        )

    async def disconnect(
        self, websocket: WebSocket, room_id: int, user_id: int, username: str
    ) -> None:
        """Remove a WebSocket connection from a room and notify others."""
        if room_id in self._rooms:
            self._rooms[room_id] = [
                (ws, uid, uname)
                for ws, uid, uname in self._rooms[room_id]
                if ws is not websocket
            ]

            # Clean up empty rooms
            if not self._rooms[room_id]:
                del self._rooms[room_id]

        logger.info(f"User {username} (id={user_id}) disconnected from room {room_id}")

        # Notify remaining users
        await self.broadcast(
            room_id,
            {
                "type": "user_left",
                "data": {"user_id": user_id, "username": username},
            },
        )

    async def broadcast(
        self,
        room_id: int,
        message: dict,
        exclude_user: int | None = None,
    ) -> None:
        """Send a JSON message to all connected clients in a room."""
        if room_id not in self._rooms:
            return

        payload = json.dumps(message)
        stale_connections = []

        for ws, uid, uname in self._rooms[room_id]:
            if exclude_user is not None and uid == exclude_user:
                continue
            try:
                await ws.send_text(payload)
            except Exception:
                stale_connections.append((ws, uid, uname))
                logger.warning(f"Failed to send to user {uname} in room {room_id}")

        # Remove stale connections
        for conn in stale_connections:
            self._rooms[room_id].remove(conn)

    async def broadcast_message(
        self, room_id: int, message_data: dict
    ) -> None:
        """Broadcast a new chat message to all clients in a room."""
        await self.broadcast(
            room_id,
            {"type": "message", "data": message_data},
        )

    async def broadcast_typing(
        self, room_id: int, user_id: int, username: str, is_typing: bool
    ) -> None:
        """Broadcast a typing indicator to all other clients in a room."""
        event_type = "typing" if is_typing else "stop_typing"
        await self.broadcast(
            room_id,
            {
                "type": event_type,
                "data": {"user_id": user_id, "username": username},
            },
            exclude_user=user_id,
        )

    def get_online_users(self, room_id: int) -> list[dict]:
        """Return a list of unique online users in a room."""
        if room_id not in self._rooms:
            return []

        seen: set[int] = set()
        users: list[dict] = []
        for _, uid, uname in self._rooms[room_id]:
            if uid not in seen:
                seen.add(uid)
                users.append({"user_id": uid, "username": uname})
        return users

    def get_room_connection_count(self, room_id: int) -> int:
        """Return the number of active connections in a room."""
        return len(self._rooms.get(room_id, []))


# Singleton instance used across the application
manager = ConnectionManager()
