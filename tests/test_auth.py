from fastapi.testclient import TestClient


def test_register_success(client: TestClient):
    """A new user can register and receives a JWT token."""
    resp = client.post(
        "/auth/register",
        json={
            "username": "newuser",
            "email": "new@example.com",
            "password": "strongpass123",
        },
    )
    assert resp.status_code == 201
    data = resp.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"
    assert data["user"]["username"] == "newuser"
    assert data["user"]["email"] == "new@example.com"


def test_register_duplicate_username(client: TestClient):
    """Registration fails if the username is already taken."""
    payload = {
        "username": "dupeuser",
        "email": "dupe@example.com",
        "password": "strongpass123",
    }
    client.post("/auth/register", json=payload)

    resp = client.post(
        "/auth/register",
        json={**payload, "email": "other@example.com"},
    )
    assert resp.status_code == 409
    assert "Username already taken" in resp.json()["detail"]


def test_register_short_password(client: TestClient):
    """Registration fails if password is too short."""
    resp = client.post(
        "/auth/register",
        json={
            "username": "shortpw",
            "email": "short@example.com",
            "password": "abc",
        },
    )
    assert resp.status_code == 422


def test_login_success(client: TestClient):
    """A registered user can log in with correct credentials."""
    client.post(
        "/auth/register",
        json={
            "username": "loginuser",
            "email": "login@example.com",
            "password": "strongpass123",
        },
    )

    resp = client.post(
        "/auth/login",
        json={"username": "loginuser", "password": "strongpass123"},
    )
    assert resp.status_code == 200
    assert "access_token" in resp.json()


def test_login_wrong_password(client: TestClient):
    """Login fails with incorrect password."""
    client.post(
        "/auth/register",
        json={
            "username": "wrongpw",
            "email": "wrongpw@example.com",
            "password": "strongpass123",
        },
    )

    resp = client.post(
        "/auth/login",
        json={"username": "wrongpw", "password": "wrongpassword"},
    )
    assert resp.status_code == 401


def test_me_authenticated(client: TestClient, auth_headers: dict):
    """The /auth/me endpoint returns the current user's profile."""
    resp = client.get("/auth/me", headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json()["username"] == "testuser"


def test_me_unauthenticated(client: TestClient):
    """The /auth/me endpoint rejects requests without a token."""
    resp = client.get("/auth/me")
    assert resp.status_code == 403
