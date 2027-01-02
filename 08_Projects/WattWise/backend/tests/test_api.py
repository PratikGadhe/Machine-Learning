from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

from app.db.session import get_session


def test_health_is_ok(client, registered):
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "ok", "model": "ok"}


def test_health_without_a_model_is_degraded(client):
    response = client.get("/api/v1/health")
    assert response.status_code == 503
    assert response.json() == {
        "status": "degraded", "database": "ok", "model": "unavailable",
    }


def test_health_reports_an_unreachable_database(app):
    broken = create_engine("postgresql+psycopg://nobody@127.0.0.1:1/none")
    app.dependency_overrides[get_session] = lambda: Session(broken)

    response = TestClient(app).get("/api/v1/health")

    assert response.status_code == 503
    assert response.json() == {
        "status": "degraded", "database": "unavailable", "model": "unavailable",
    }


def test_unknown_path_uses_the_error_shape(client):
    response = client.get("/api/v1/nothing")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "not_found"


def test_invalid_input_names_the_field(app):
    @app.get("/test-only/{number}")
    def needs_a_number(number: int):
        return number

    response = TestClient(app).get("/test-only/abc")

    assert response.status_code == 422
    error = response.json()["error"]
    assert error["code"] == "invalid_request"
    assert error["details"][0]["field"] == "path.number"


def test_unexpected_errors_do_not_leak_details(app):
    @app.get("/test-only/crash")
    def crash():
        raise RuntimeError("secret internal detail")

    response = TestClient(app, raise_server_exceptions=False).get("/test-only/crash")

    assert response.status_code == 500
    assert response.json()["error"]["code"] == "internal_error"
    assert "secret" not in response.text


def test_only_the_configured_origin_is_allowed(client):
    def allowed(origin):
        response = client.get("/api/v1/health", headers={"Origin": origin})
        return response.headers.get("access-control-allow-origin")

    assert allowed("http://localhost:5173") == "http://localhost:5173"
    assert allowed("http://example.com") is None


def test_database_failure_is_a_503_without_details(app):
    broken = create_engine("postgresql+psycopg://nobody@127.0.0.1:1/none")
    app.dependency_overrides[get_session] = lambda: Session(broken)

    response = TestClient(app, raise_server_exceptions=False).get("/api/v1/models")

    assert response.status_code == 503
    assert response.json()["error"]["message"] == "The database is not available."


ORIGIN = {"Origin": "http://localhost:5173"}


def test_server_errors_can_be_read_by_the_web_page(app):
    @app.get("/test-only/crash")
    def crash():
        raise RuntimeError("secret internal detail")

    response = TestClient(app, raise_server_exceptions=False).get(
        "/test-only/crash", headers=ORIGIN
    )

    assert response.status_code == 500
    assert response.headers["access-control-allow-origin"] == ORIGIN["Origin"]
    assert "secret" not in response.text


def test_a_database_without_tables_says_how_to_fix_it(client, session):
    # Rolled back with the rest of the test.
    session.execute(text("DROP TABLE predictions, models, training_runs, energy_readings"))
    session.commit()

    health = client.get("/api/v1/health")
    assert health.json()["database"] == "unavailable"

    session.rollback()
    response = client.get("/api/v1/models", headers=ORIGIN)
    assert response.status_code == 503
    assert "migrations" in response.json()["error"]["message"]
    assert response.headers["access-control-allow-origin"] == ORIGIN["Origin"]
