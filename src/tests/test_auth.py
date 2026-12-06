"""Authentication, session ownership and admin RBAC tests."""
from __future__ import annotations

from tests.conftest import DEMO_CODE, admin_auth, admin_login, auth, new_session


def test_create_session_requires_demo_code(client):
    response = client.post("/api/v1/cs/sessions", json={"userId": 1001})
    assert response.status_code == 401
    assert response.json()["code"] == "CS_UNAUTHORIZED"


def test_create_session_rejects_non_whitelisted_user(client):
    response = client.post("/api/v1/cs/sessions", json={"userId": 1004},
                           headers={"X-Demo-Access-Code": DEMO_CODE})
    assert response.status_code == 401
    assert "白名单" in response.json()["message"]


def test_session_routes_require_bearer(client):
    response = client.get("/api/v1/cs/sessions")
    assert response.status_code == 401
    assert response.json()["code"] == "CS_UNAUTHORIZED"


def test_invalid_bearer_rejected(client):
    response = client.get("/api/v1/cs/sessions", headers=auth("not-a-jwt"))
    assert response.status_code == 401


def test_session_token_is_bound_to_session(client):
    session = new_session(client)
    other = new_session(client, 1002)
    response = client.get(f"/api/v1/cs/sessions/{other['sessionId']}/messages",
                          headers=auth(session["sessionToken"]))
    assert response.status_code == 404
    assert response.json()["code"] == "CS_SESSION_NOT_FOUND"


def test_cross_user_session_access_is_denied(client):
    session = new_session(client, 1001)
    other = new_session(client, 1002)
    response = client.get(f"/api/v1/cs/sessions/{session['sessionId']}",
                          headers=auth(other["sessionToken"]))
    assert response.status_code == 404


def test_session_token_refresh(client):
    session = new_session(client)
    response = client.post(f"/api/v1/cs/sessions/{session['sessionId']}/token/refresh",
                           headers=auth(session["sessionToken"]))
    assert response.status_code == 200
    data = response.json()["data"]
    assert data["sessionToken"]
    assert data["expiresIn"] > 0


def test_refresh_other_session_token_denied(client):
    session = new_session(client)
    other = new_session(client)
    response = client.post(f"/api/v1/cs/sessions/{other['sessionId']}/token/refresh",
                           headers=auth(session["sessionToken"]))
    assert response.status_code == 404


def test_admin_login_success(client):
    data = admin_login(client)
    assert data["token"]
    assert data["admin"]["role"] == "admin"
    assert data["admin"]["username"] == "jiangwan"


def test_admin_login_wrong_password(client):
    response = client.post("/api/v1/cs/admin/auth/login",
                           json={"username": "jiangwan", "password": "wrong"})
    assert response.status_code == 401
    assert response.json()["code"] == "CS_ADMIN_LOGIN_FAILED"


def test_disabled_admin_cannot_login(client):
    response = client.post("/api/v1/cs/admin/auth/login",
                           json={"username": "hanmei", "password": "demo2026"})
    assert response.status_code == 401


def test_admin_account_locks_after_failures(client):
    for _ in range(4):
        response = client.post("/api/v1/cs/admin/auth/login",
                               json={"username": "xuchuan", "password": "wrong"})
        assert response.status_code == 401
    fifth = client.post("/api/v1/cs/admin/auth/login",
                        json={"username": "xuchuan", "password": "wrong"})
    assert fifth.status_code == 423
    # Even the correct password is rejected while locked.
    locked = client.post("/api/v1/cs/admin/auth/login",
                         json={"username": "xuchuan", "password": "demo2026"})
    assert locked.status_code == 423


def test_admin_me(client):
    headers = admin_auth(client)
    data = client.get("/api/v1/cs/admin/me", headers=headers).json()["data"]
    assert data["username"] == "jiangwan"


def test_admin_logout(client):
    headers = admin_auth(client)
    assert client.post("/api/v1/cs/admin/auth/logout", headers=headers).json()["data"]["loggedOut"] is True


def test_operator_cannot_access_admin_only_routes(client):
    headers = admin_auth(client, "suye")  # operator
    response = client.get("/api/v1/cs/admin/model-configs", headers=headers)
    assert response.status_code == 403
    assert response.json()["code"] == "CS_FORBIDDEN"


def test_auditor_cannot_access_kb_routes(client):
    headers = admin_auth(client, "guqing")  # auditor
    response = client.get("/api/v1/cs/admin/kb/articles", headers=headers)
    assert response.status_code == 403


def test_auditor_can_read_audit_logs_and_metrics(client):
    headers = admin_auth(client, "guqing")
    assert client.get("/api/v1/cs/admin/audit-logs", headers=headers).status_code == 200
    assert client.get("/api/v1/cs/admin/metrics/overview", headers=headers).status_code == 200


def test_malformed_admin_token_rejected(client):
    response = client.get("/api/v1/cs/admin/me", headers=auth("broken.token.value"))
    assert response.status_code == 401


def test_session_token_cannot_access_admin_routes(client):
    session = new_session(client)
    response = client.get("/api/v1/cs/admin/me", headers=auth(session["sessionToken"]))
    assert response.status_code == 401


def test_close_session_then_send_is_rejected(client):
    session = new_session(client)
    response = client.post(f"/api/v1/cs/sessions/{session['sessionId']}/close",
                           headers=auth(session["sessionToken"]))
    assert response.status_code == 200
    assert response.json()["data"]["status"] == "closed"
    response = client.post(
        f"/api/v1/cs/sessions/{session['sessionId']}/messages",
        json={"clientMessageId": "after-close", "messageType": "text", "content": "你好"},
        headers=auth(session["sessionToken"]),
    )
    assert response.status_code == 409
    assert response.json()["code"] == "CS_SESSION_CLOSED"
