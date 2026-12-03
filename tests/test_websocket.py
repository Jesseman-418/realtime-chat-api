from app.routers import messages
from tests.conftest import TestingSessionLocal


def test_live_delivery_and_persistence(client, auth_headers, second_user_headers, monkeypatch):
    monkeypatch.setattr(messages, "SessionLocal", TestingSessionLocal)
    room_id = client.post("/rooms", json={"name": "Live demo"}, headers=auth_headers).json()["id"]
    joined = client.post(f"/rooms/{room_id}/join", headers=second_user_headers)
    assert joined.is_success
    socket_url = f"/ws/{room_id}?token="
    owner_token = auth_headers["Authorization"].split()[1]
    member_token = second_user_headers["Authorization"].split()[1]

    with client.websocket_connect(socket_url + owner_token) as owner:
        assert owner.receive_json()["type"] == "online_users"
        with client.websocket_connect(socket_url + member_token) as member:
            assert member.receive_json()["type"] == "online_users"
            assert owner.receive_json()["type"] == "user_joined"
            owner.send_json({"type": "message", "data": {"content": "Live delivery"}})
            event = member.receive_json()
            assert event["type"] == "message"
            assert event["data"]["content"] == "Live delivery"

    history = client.get(f"/rooms/{room_id}/messages").json()["messages"]
    assert [message["id"] for message in history] == [event["data"]["id"]]
