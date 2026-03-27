from fastapi.testclient import TestClient


def test_create_room(client: TestClient, auth_headers: dict):
    """An authenticated user can create a room and is auto-added as a member."""
    resp = client.post(
        "/rooms",
        json={"name": "General", "description": "Main chat room"},
        headers=auth_headers,
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["name"] == "General"
    assert data["description"] == "Main chat room"
    assert len(data["members"]) == 1
    assert data["members"][0]["username"] == "testuser"


def test_create_duplicate_room(client: TestClient, auth_headers: dict):
    """Creating a room with a duplicate name returns 409."""
    client.post(
        "/rooms",
        json={"name": "Dupes"},
        headers=auth_headers,
    )
    resp = client.post(
        "/rooms",
        json={"name": "Dupes"},
        headers=auth_headers,
    )
    assert resp.status_code == 409


def test_list_rooms(client: TestClient, auth_headers: dict):
    """Listing rooms returns all created rooms with member counts."""
    client.post("/rooms", json={"name": "Room A"}, headers=auth_headers)
    client.post("/rooms", json={"name": "Room B"}, headers=auth_headers)

    resp = client.get("/rooms")
    assert resp.status_code == 200
    rooms = resp.json()
    assert len(rooms) == 2
    names = {r["name"] for r in rooms}
    assert names == {"Room A", "Room B"}


def test_get_room_detail(client: TestClient, auth_headers: dict):
    """Getting a room by ID returns its full details including members."""
    create_resp = client.post(
        "/rooms", json={"name": "Detail Room"}, headers=auth_headers
    )
    room_id = create_resp.json()["id"]

    resp = client.get(f"/rooms/{room_id}")
    assert resp.status_code == 200
    assert resp.json()["name"] == "Detail Room"


def test_join_and_leave_room(
    client: TestClient, auth_headers: dict, second_user_headers: dict
):
    """A second user can join a room and then leave it."""
    create_resp = client.post(
        "/rooms", json={"name": "Joinable"}, headers=auth_headers
    )
    room_id = create_resp.json()["id"]

    # Second user joins
    join_resp = client.post(f"/rooms/{room_id}/join", headers=second_user_headers)
    assert join_resp.status_code == 200
    assert len(join_resp.json()["members"]) == 2

    # Second user leaves
    leave_resp = client.post(f"/rooms/{room_id}/leave", headers=second_user_headers)
    assert leave_resp.status_code == 200
    assert len(leave_resp.json()["members"]) == 1


def test_owner_cannot_leave(client: TestClient, auth_headers: dict):
    """The room owner cannot leave their own room."""
    create_resp = client.post(
        "/rooms", json={"name": "Owned Room"}, headers=auth_headers
    )
    room_id = create_resp.json()["id"]

    resp = client.post(f"/rooms/{room_id}/leave", headers=auth_headers)
    assert resp.status_code == 400
    assert "owner" in resp.json()["detail"].lower()


def test_get_nonexistent_room(client: TestClient):
    """Requesting a room that does not exist returns 404."""
    resp = client.get("/rooms/9999")
    assert resp.status_code == 404
