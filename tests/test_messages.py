from fastapi.testclient import TestClient


def _create_room_and_get_id(client: TestClient, headers: dict, name: str = "Chat") -> int:
    """Helper to create a room and return its ID."""
    resp = client.post("/rooms", json={"name": name}, headers=headers)
    return resp.json()["id"]


def test_send_message(client: TestClient, auth_headers: dict):
    """A room member can send a message via the REST endpoint."""
    room_id = _create_room_and_get_id(client, auth_headers)

    resp = client.post(
        f"/rooms/{room_id}/messages",
        json={"content": "Hello, world!"},
        headers=auth_headers,
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["content"] == "Hello, world!"
    assert data["sender"]["username"] == "testuser"
    assert data["room_id"] == room_id


def test_send_message_non_member(
    client: TestClient, auth_headers: dict, second_user_headers: dict
):
    """A non-member cannot send messages to a room."""
    room_id = _create_room_and_get_id(client, auth_headers)

    resp = client.post(
        f"/rooms/{room_id}/messages",
        json={"content": "Sneaky message"},
        headers=second_user_headers,
    )
    assert resp.status_code == 403


def test_get_messages_pagination(client: TestClient, auth_headers: dict):
    """Message history supports pagination and returns correct metadata."""
    room_id = _create_room_and_get_id(client, auth_headers)

    # Send 5 messages
    for i in range(5):
        client.post(
            f"/rooms/{room_id}/messages",
            json={"content": f"Message {i}"},
            headers=auth_headers,
        )

    # Get first page with limit 2
    resp = client.get(f"/rooms/{room_id}/messages?page=1&limit=2")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data["messages"]) == 2
    assert data["total"] == 5
    assert data["has_next"] is True
    assert data["page"] == 1

    # Get last page
    resp = client.get(f"/rooms/{room_id}/messages?page=3&limit=2")
    data = resp.json()
    assert len(data["messages"]) == 1
    assert data["has_next"] is False


def test_search_messages(client: TestClient, auth_headers: dict):
    """Messages can be searched by content keyword."""
    room_id = _create_room_and_get_id(client, auth_headers)

    client.post(
        f"/rooms/{room_id}/messages",
        json={"content": "The weather is nice today"},
        headers=auth_headers,
    )
    client.post(
        f"/rooms/{room_id}/messages",
        json={"content": "Let's discuss the project"},
        headers=auth_headers,
    )
    client.post(
        f"/rooms/{room_id}/messages",
        json={"content": "Nice work on the demo"},
        headers=auth_headers,
    )

    resp = client.get(f"/rooms/{room_id}/messages?search=nice")
    assert resp.status_code == 200
    data = resp.json()
    assert data["total"] == 2
    contents = [m["content"] for m in data["messages"]]
    assert all("nice" in c.lower() for c in contents)


def test_messages_empty_room(client: TestClient, auth_headers: dict):
    """Getting messages from an empty room returns an empty list."""
    room_id = _create_room_and_get_id(client, auth_headers)

    resp = client.get(f"/rooms/{room_id}/messages")
    assert resp.status_code == 200
    data = resp.json()
    assert data["messages"] == []
    assert data["total"] == 0


def test_messages_nonexistent_room(client: TestClient):
    """Getting messages for a non-existent room returns 404."""
    resp = client.get("/rooms/9999/messages")
    assert resp.status_code == 404
