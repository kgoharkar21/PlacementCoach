from collections.abc import Iterator
from secrets import token_urlsafe
from uuid import uuid4

import pytest
from app.core.config import Settings
from app.core.identity import COOKIE
from app.main import create_app
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from tests.database import isolated_database

AUTH = "/api/v1/auth"
ME = "/api/v1/profile/me"
COMPLETION = "/api/v1/profile/completion"
HEADERS = {"Origin": "http://127.0.0.1:3000", "X-CareerPilot": "1"}


@pytest.fixture(scope="module")
def client() -> Iterator[TestClient]:
    with isolated_database():
        settings = Settings(app_env="test", cors_origins=[HEADERS["Origin"]])
        with TestClient(
            create_app(settings), base_url="https://testserver", headers=HEADERS
        ) as browser:
            yield browser


def new_account(client: TestClient) -> dict[str, str]:
    client.cookies.clear()
    login = {"email": f"{uuid4().hex}@example.com", "password": token_urlsafe(20)}
    response = client.post(
        AUTH + "/register",
        json={
            **login,
            "full_name": "Sample Student",
            "confirm_password": login["password"],
        },
    )
    assert response.status_code == 201, response.text
    assert "password" not in response.text and not response.cookies
    return login


def sign_in(client: TestClient) -> dict[str, str]:
    login = new_account(client)
    result = client.post(AUTH + "/login", json=login)
    assert result.status_code == 204
    assert result.headers.get("x-first-login") == "1"
    for option in ["HttpOnly", "Secure", "SameSite=lax", "Max-Age="]:
        assert option in result.headers["set-cookie"]
    assert not result.content
    return login


def test_registration_login_and_duplicates(client: TestClient) -> None:
    login = new_account(client)
    duplicate = dict(
        login,
        email=login["email"].upper(),
        full_name="Other",
        confirm_password=login["password"],
    )
    assert client.post(AUTH + "/register", json=duplicate).status_code == 409
    wrong = client.post(AUTH + "/login", json=dict(login, password="wrong"))
    assert wrong.status_code == 401
    assert login["email"] not in wrong.text
    assert client.get(ME).status_code == 401
    with client.app.state.engine.begin() as conn:
        row = conn.execute(
            text("SELECT id, hashed_password FROM auth_users WHERE email=:email"), login
        ).one()
        assert row.hashed_password != login["password"]
        with pytest.raises(IntegrityError), conn.begin_nested():
            conn.execute(
                text(
                    "INSERT INTO student_profiles (user_id, full_name) VALUES (:id, 'Duplicate')"
                ),
                {"id": row.id},
            )


@pytest.mark.parametrize(
    "invalid",
    [
        {"email": "bad"},
        {"password": "tiny"},
        {"confirm_password": "different"},
        {"full_name": "  "},
        {"is_superuser": True},
        {"is_verified": True},
    ],
)
def test_registration_validation(client: TestClient, invalid: dict) -> None:
    password = token_urlsafe(20)
    data = {
        "email": "dummy@example.com",
        "full_name": "Sample",
        "password": password,
        "confirm_password": password,
        **invalid,
    }
    response = client.post(AUTH + "/register", json=data)
    assert response.status_code == 422
    assert password not in response.text


def test_persistence_and_completion(client: TestClient) -> None:
    login = sign_in(client)
    data = client.get(ME)
    assert data.status_code == 200 and "no-store" in data.headers["cache-control"]
    assert data.json()["full_name"] == "Sample Student"
    assert data.json()["email"] == login["email"]
    assert data.json()["completion"]["percent"] == 20
    assert not {"user_id", "id", "hashed_password", "token"}.intersection(data.json())
    update = {
        "full_name": "Updated Student",
        "phone": "+1 202 555 0100",
        "college": "Test College",
        "degree": "BSc",
        "branch": "CS",
        "graduation_year": 2028,
        "technical_skills": ["SQL", "SQL"],
        "target_roles": ["Analyst"],
        "career_interests": ["Data"],
        "preferred_locations": ["Remote"],
    }
    result = client.put(ME, json=update)
    assert result.status_code == 200, result.text
    assert result.json()["technical_skills"] == ["SQL"]
    assert result.json()["updated_at"] > data.json()["updated_at"]
    assert client.get(COMPLETION).json() == {
        "completed": 10,
        "total": 10,
        "percent": 100,
    }
    assert client.put(ME, json={"phone": None}).json()["phone"] is None
    assert client.post(AUTH + "/logout").status_code == 204
    again = client.post(AUTH + "/login", json=login)
    assert again.status_code == 204 and "x-first-login" not in again.headers
    assert client.get(ME).json()["college"] == "Test College"


def test_invalid_fields_and_owner_manipulation(client: TestClient) -> None:
    sign_in(client)
    for change in (
        {"phone": "abc"},
        {"phone": "123"},
        {"graduation_year": 1800},
        {"graduation_year": 2200},
        {"graduation_year": "2025"},
        {"college": "   "},
        {"full_name": None},
        {"technical_skills": [" "]},
        {"email": "foreign@example.com"},
        {"user_id": str(uuid4())},
    ):
        assert client.put(ME, json=change).status_code == 422
    assert client.get(ME).json()["full_name"] == "Sample Student"


def test_cross_user_access(client: TestClient) -> None:
    alice = sign_in(client)
    client.put(ME, json={"college": "Private A"})
    with client.app.state.engine.connect() as conn:
        other = str(
            conn.scalar(text("SELECT id FROM auth_users WHERE email=:email"), alice)
        )
    bob = sign_in(client)
    assert client.get(ME, params={"user_id": other}).json()["email"] == bob["email"]
    assert client.get(ME).json()["college"] is None
    assert client.get("/api/v1/profile/" + other).status_code == 404
    assert (
        client.put(ME, json={"user_id": other, "college": "Overwrite"}).status_code
        == 422
    )
    client.put(ME, params={"user_id": other}, json={"college": "Private B"})
    assert client.post(AUTH + "/login", json=alice).status_code == 204
    assert client.get(ME).json()["college"] == "Private A"


def test_unauthorized_and_tampered(client: TestClient) -> None:
    client.cookies.clear()
    for url in [ME, COMPLETION]:
        assert client.get(url).status_code == 401
    assert client.put(ME, json={"degree": "BSc"}).status_code == 401
    assert client.post(AUTH + "/logout").status_code == 401
    sign_in(client)
    raw = client.cookies[COOKIE]
    client.cookies.clear()
    for token in [token_urlsafe(32), raw + "x"]:
        assert (
            client.get(ME, headers={"cookie": f"{COOKIE}={token}"}).status_code == 401
        )


def test_logout_invalidates_cookie_replay(client: TestClient) -> None:
    sign_in(client)
    raw = client.cookies[COOKIE]
    with client.app.state.engine.connect() as conn:
        assert not conn.scalar(
            text("SELECT count(*) FROM auth_sessions WHERE token=:token"),
            {"token": raw},
        )
    assert client.post(AUTH + "/logout").status_code == 204
    assert COOKIE not in client.cookies
    assert client.get(ME, headers={"cookie": f"{COOKIE}={raw}"}).status_code == 401


def test_server_expiry_and_deleted_identity(client: TestClient) -> None:
    account = sign_in(client)
    with client.app.state.engine.begin() as conn:
        conn.execute(
            text(
                "UPDATE auth_sessions SET created_at=now()-interval '40 days' WHERE user_id=(SELECT id FROM auth_users WHERE email=:email)"
            ),
            account,
        )
    assert client.get(ME).status_code == 401
    assert client.post(AUTH + "/login", json=account).status_code == 204
    with client.app.state.engine.begin() as conn:
        conn.execute(text("DELETE FROM auth_users WHERE email=:email"), account)
    assert client.get(ME).status_code == 401


def test_csrf_blocks_writes(client: TestClient) -> None:
    sign_in(client)
    for headers in [
        {"Origin": "https://other.invalid"},
        {"X-CareerPilot": ""},
        {"Origin": ""},
    ]:
        assert (
            client.put(ME, headers=headers, json={"degree": "Forged"}).status_code
            == 403
        )
        assert client.post(AUTH + "/logout", headers=headers).status_code == 403
        assert client.post(AUTH + "/login", headers=headers, json={}).status_code == 403
    assert client.get(ME).json()["degree"] is None
