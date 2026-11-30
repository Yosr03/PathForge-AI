from fastapi.testclient import TestClient

from unittest.mock import AsyncMock, MagicMock

from app.main import create_app

def fake_llm_service_factory():
    service = MagicMock()
    service.ready = True
    service.close = AsyncMock()
    return service



def fake_rag_service_factory():
    service = MagicMock()
    service.ready = True
    service.initialize = AsyncMock()
    service.close = AsyncMock()
    return service


app = create_app(
    rag_service_factory=fake_rag_service_factory,
    llm_service_factory=fake_llm_service_factory,
)


def test_root_endpoint():
    with TestClient(app) as client:
        response = client.get("/")

        assert response.status_code == 200

        data = response.json()

        assert data["application"] == "PathForge AI"
        assert data["version"] == "1.0.0"
        assert data["status"] == "running"


def test_swagger_documentation():
    with TestClient(app) as client:
        response = client.get("/docs")

        assert response.status_code == 200
        assert "Swagger UI" in response.text


def test_openapi_schema():
    with TestClient(app) as client:
        response = client.get("/openapi.json")

        assert response.status_code == 200

        schema = response.json()

        assert schema["info"]["title"] == "PathForge AI API"
        assert schema["info"]["version"] == "1.0.0"
        assert "/" in schema["paths"]


def test_lifespan():
    with TestClient(app):
        assert app.state.started is True

    assert app.state.started is False


def test_allowed_cors_origin():
    with TestClient(app) as client:
        response = client.options(
            "/",
            headers={
                "Origin": "http://localhost:5173",
                "Access-Control-Request-Method": "GET",
            },
        )

        assert response.status_code == 200
        assert (
            response.headers["access-control-allow-origin"]
            == "http://localhost:5173"
        )


def test_disallowed_cors_origin():
    with TestClient(app) as client:
        response = client.options(
            "/",
            headers={
                "Origin": "https://unknown-domain.example",
                "Access-Control-Request-Method": "GET",
            },
        )

        assert response.status_code == 400
        assert "access-control-allow-origin" not in response.headers
