import socket

import pytest
from app.core.config import Settings, load_settings
from app.main import create_app
from app.schemas.health import Health
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy import text


def test_startup_and_live_database() -> None:
    with TestClient(create_app()) as client:
        with client.app.state.engine.connect() as conn:
            assert conn.scalar(text("SELECT 1")) == 1
        response = client.get("/api/v1/health")
        assert response.status_code == 200
        assert response.headers["cache-control"] == "no-store"
        assert response.json() == {"backend": "running", "database": "connected"}


def test_unavailable_database() -> None:
    # Hold a non-listening local port so this test never touches a live database.
    with socket.socket() as port:
        port.bind(("127.0.0.1", 0))
        url = f"postgresql://127.0.0.1:{port.getsockname()[1]}/unavailable"
        with TestClient(create_app(Settings(database_url=url))) as client:
            response = client.get("/api/v1/health")
            assert response.status_code == 200
            assert response.json() == {"backend": "running", "database": "unavailable"}


@pytest.mark.parametrize(
    "field,value",
    [
        ("DATABASE_URL", "sqlite:///wrong"),
        ("DATABASE_URL", "postgresql://localhost"),
        ("DATABASE_URL", "malformed-private-value"),
        ("APP_ENV", "invalid"),
        ("CORS_ORIGINS", '["*"]'),
        ("CORS_ORIGINS", "invalid"),
        ("CORS_ORIGINS", '["https://example.com/path"]'),
    ],
)
def test_bad_settings_fail_safely(
    monkeypatch: pytest.MonkeyPatch, field: str, value: str
) -> None:
    monkeypatch.setenv(field, value)
    with pytest.raises(RuntimeError, match="Invalid backend configuration") as exc:
        load_settings()
    assert value not in str(exc.value)


def test_api_contract_and_origins() -> None:
    allowed = str(load_settings().cors_origins[0]).rstrip("/")
    with TestClient(create_app()) as client:
        assert client.get("/docs").status_code == 200
        spec = client.get("/openapi.json").json()
        assert "/api/v1/health" in spec["paths"]
        headers = {"Origin": allowed, "Access-Control-Request-Method": "GET"}
        response = client.options("/api/v1/health", headers=headers)
        assert response.headers["access-control-allow-origin"] == allowed
        headers["Origin"] = "https://foreign.invalid"
        denied = client.options("/api/v1/health", headers=headers)
        assert "access-control-allow-origin" not in denied.headers
        assert client.post("/api/v1/health").status_code == 405
        assert client.get("/unknown").json()["code"] == "http_error"


def test_response_rejects_invalid_state_or_extra_fields() -> None:
    with pytest.raises(ValidationError):
        Health.model_validate({"backend": "running", "database": "unknown"})
    with pytest.raises(ValidationError):
        Health.model_validate(
            {"backend": "running", "database": "connected", "url": "private"}
        )


def test_validation_and_server_errors_are_sanitized() -> None:
    app = create_app()

    @app.get("/test")
    def probe(count: int) -> None:
        raise RuntimeError("private failure")

    with TestClient(app, raise_server_exceptions=False) as client:
        invalid = client.get("/test?count=personal")
        assert invalid.status_code == 422
        assert "personal" not in invalid.text
        failed = client.get("/test?count=1")
        assert failed.status_code == 500
        assert "private failure" not in failed.text
