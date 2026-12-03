# Realtime Chat API

[Live API and Swagger UI](https://realtime-chat-api-production-b9abe7bd.up.railway.app/docs) · [Public OpenAPI reference](https://realtime-chat-api-tan.vercel.app/docs) · [CI test runs](https://github.com/Jesseman-418/realtime-chat-api/actions)

A production-style real-time chat API built with **FastAPI**, **WebSockets**, **SQLAlchemy**, and **JWT authentication**. Supports chat rooms, paginated message history, case-insensitive message search, typing indicators, and online presence tracking.

## Architecture

```
┌─────────────┐     HTTP/REST      ┌──────────────────────┐
│   Client     │ ◄──────────────► │   FastAPI Routers     │
│              │                   │  ├── /auth            │
│              │     WebSocket     │  ├── /rooms           │
│              │ ◄──────────────► │  └── /ws/{room_id}    │
└─────────────┘                   └──────────┬───────────┘
                                             │
                                  ┌──────────▼───────────┐
                                  │   Service Layer       │
                                  │  ├── auth service     │
                                  │  └── chat service     │
                                  └──────────┬───────────┘
                                             │
                                  ┌──────────▼───────────┐
                                  │   SQLAlchemy ORM      │
                                  │   (SQLite / any DB)   │
                                  └──────────────────────┘
```

**Key design decisions:**

- **Service layer** separates business logic from HTTP routing, keeping routers thin and testable
- **WebSocket manager** uses a singleton pattern with room-scoped connection tracking for efficient broadcasts
- **Pydantic schemas** provide strict input validation and serialization distinct from ORM models
- **JWT auth** is stateless — no session store required, scales horizontally
- **SQLite** for zero-config portability; swap to PostgreSQL by changing one connection string

## Tech Stack

| Component | Technology |
|-----------|-----------|
| Framework | FastAPI 0.115 |
| Real-time | WebSockets (native FastAPI) |
| ORM | SQLAlchemy 2.0 (mapped_column style) |
| Database | SQLite (swappable) |
| Auth | JWT (python-jose) + bcrypt |
| Validation | Pydantic v2 |
| Tests | pytest + httpx |

## Quick Start

```bash
# Clone and enter the project
git clone https://github.com/yourusername/realtime-chat-api.git
cd realtime-chat-api

# Create a virtual environment
python3 -m venv .venv
source .venv/bin/activate

# Install dependencies
make install

# Run the server
make run
```

The API will be available at `http://localhost:8000`. Interactive docs are at `http://localhost:8000/docs`.

## API Reference

### Authentication

| Method | Endpoint | Description | Auth |
|--------|----------|-------------|------|
| POST | `/auth/register` | Create a new account | No |
| POST | `/auth/login` | Get an access token | No |
| GET | `/auth/me` | Get current user profile | Yes |

**Register:**
```bash
curl -X POST http://localhost:8000/auth/register \
  -H "Content-Type: application/json" \
  -d '{"username": "alice", "email": "alice@example.com", "password": "securepass123"}'
```

**Login:**
```bash
curl -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username": "alice", "password": "securepass123"}'
```

### Rooms

| Method | Endpoint | Description | Auth |
|--------|----------|-------------|------|
| GET | `/rooms` | List all rooms | No |
| POST | `/rooms` | Create a room | Yes |
| GET | `/rooms/{id}` | Get room details + members | No |
| POST | `/rooms/{id}/join` | Join a room | Yes |
| POST | `/rooms/{id}/leave` | Leave a room | Yes |

### Messages

| Method | Endpoint | Description | Auth |
|--------|----------|-------------|------|
| GET | `/rooms/{id}/messages` | Get message history (paginated) | No |
| POST | `/rooms/{id}/messages` | Send a message (REST) | Yes |

**Query parameters for message history:**
- `page` (default: 1) — Page number
- `limit` (default: 50, max: 100) — Messages per page
- `search` — Filter messages by content

### WebSocket

Connect to `ws://localhost:8000/ws/{room_id}?token=<jwt>` for real-time messaging.

**Send a message:**
```json
{"type": "message", "data": {"content": "Hello everyone!"}}
```

**Typing indicator:**
```json
{"type": "typing", "data": {}}
```

**Stop typing:**
```json
{"type": "stop_typing", "data": {}}
```

**Server broadcasts:**
```json
{"type": "message", "data": {"id": 1, "content": "Hello!", "sender": {...}, "room_id": 1, "created_at": "..."}}
{"type": "typing", "data": {"user_id": 2, "username": "bob"}}
{"type": "stop_typing", "data": {"user_id": 2, "username": "bob"}}
{"type": "user_joined", "data": {"user_id": 2, "username": "bob"}}
{"type": "user_left", "data": {"user_id": 2, "username": "bob"}}
{"type": "online_users", "data": {"users": [{"user_id": 1, "username": "alice"}]}}
```

## Project Structure

```
app/
├── main.py              # FastAPI app, CORS, lifespan
├── config.py            # Pydantic settings (env vars / .env file)
├── database.py          # SQLAlchemy engine, session, Base
├── models/              # SQLAlchemy ORM models
│   ├── user.py          # User model
│   ├── room.py          # Room model + membership association table
│   └── message.py       # Message model
├── schemas/             # Pydantic request/response schemas
│   ├── user.py          # UserCreate, UserLogin, UserResponse, TokenResponse
│   ├── room.py          # RoomCreate, RoomResponse, RoomDetailResponse
│   └── message.py       # MessageCreate, MessageResponse, WebSocketMessage
├── routers/             # API route handlers (thin controllers)
│   ├── auth.py          # /auth/register, /auth/login, /auth/me
│   ├── rooms.py         # /rooms CRUD + join/leave
│   └── messages.py      # /rooms/{id}/messages + /ws/{room_id}
├── services/            # Business logic layer
│   ├── auth.py          # Password hashing, JWT, user registration/auth
│   └── chat.py          # Room and message CRUD operations
└── websocket/
    └── manager.py       # ConnectionManager — room-scoped WS broadcasts
```

## Running Tests

```bash
make test
```

Tests use an in-memory SQLite database for full isolation. Each test gets a fresh database.

## Configuration

Set environment variables or create a `.env` file:

| Variable | Default | Description |
|----------|---------|-------------|
| `SECRET_KEY` | (dev default) | JWT signing key — **change in production** |
| `DATABASE_URL` | `sqlite:///./chat.db` | Database connection string |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `60` | JWT token lifetime |
| `CORS_ORIGINS` | `["*"]` | Allowed CORS origins |
| `DEBUG` | `false` | Enable SQLAlchemy query logging |

## License

MIT

## Container deployment

```sh
docker build -t realtime-chat-api .
docker run --rm -p 127.0.0.1:8000:8000 -v chat-data:/data \
  -e SECRET_KEY="$(openssl rand -hex 32)" realtime-chat-api
```

Open http://localhost:8000/docs and check `GET /health`. Deploy this container
on a service that supports WebSocket upgrades and a persistent volume. Set a
stable `SECRET_KEY` in the host environment. Run one process because presence
and WebSocket connections are held in memory. Message history is public under
the current room model, so use sample messages for demos.

The Vercel deployment serves the OpenAPI reference. Run the container to
exercise the REST operations and WebSocket flows against a running service.
