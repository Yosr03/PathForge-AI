from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.core.exceptions import register_exception_handlers


def test_internal_server_error():

    app = FastAPI()

    register_exception_handlers(app)

    @app.get("/test-error")
    async def trigger_error():
        raise RuntimeError("Sensitive internal information")

    with TestClient(
        app,
        raise_server_exceptions=False,
    ) as client:

        response = client.get("/test-error")

    assert response.status_code == 500

    assert response.json() == {
        "error": {
            "code": "INTERNAL_SERVER_ERROR",
            "message": "An internal server error occurred.",
        }
    }

    assert "Sensitive internal information" not in response.text
    assert "Traceback" not in response.text
