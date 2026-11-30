from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from fastapi.testclient import TestClient

from app.main import create_app

def fake_llm_service_factory():
    service = MagicMock()
    service.ready = True
    service.close = AsyncMock()
    return service

from app.core.dependencies import RAGServiceDep


@pytest.fixture
def application_and_service():
    service = MagicMock()

    service.ready = False

    async def initialize():
        service.ready = True

    async def close():
        service.ready = False

    service.initialize = AsyncMock(
        side_effect=initialize
    )

    service.close = AsyncMock(
        side_effect=close
    )

    factory = MagicMock(return_value=service)

    application = create_app(
        rag_service_factory=factory,
        llm_service_factory=fake_llm_service_factory,
    )

    @application.get("/test-rag")
    async def test_rag_endpoint(rag: RAGServiceDep):
        return {
            "ready": rag.ready,
            "instance_id": id(rag),
        }

    return application, service, factory


def test_lifespan_initializes_rag(application_and_service):
    application, service, factory = application_and_service

    with TestClient(application):
        assert application.state.started is True
        assert application.state.rag_service is service
        assert service.ready is True

        factory.assert_called_once()
        service.initialize.assert_awaited_once()


def test_dependency_injection(application_and_service):
    application, service, factory = application_and_service

    with TestClient(application) as client:
        response = client.get("/test-rag")

        assert response.status_code == 200
        assert response.json()["ready"] is True
        assert response.json()["instance_id"] == id(service)


def test_shared_rag_instance(application_and_service):
    application, service, factory = application_and_service

    with TestClient(application) as client:
        first = client.get("/test-rag")
        second = client.get("/test-rag")

        assert first.status_code == 200
        assert second.status_code == 200

        assert (
            first.json()["instance_id"]
            == second.json()["instance_id"]
        )

        factory.assert_called_once()
        service.initialize.assert_awaited_once()


def test_unavailable_rag_service(application_and_service):
    application, service, factory = application_and_service

    with TestClient(application) as client:
        service.ready = False

        response = client.get("/test-rag")

        assert response.status_code == 503

        assert (
            response.json()["error"]["message"]
            == "RAG service is not available."
        )


def test_missing_rag_service(application_and_service):
    application, service, factory = application_and_service

    with TestClient(application) as client:
        application.state.rag_service = None

        response = client.get("/test-rag")

        assert response.status_code == 503


def test_lifespan_closes_rag(application_and_service):
    application, service, factory = application_and_service

    with TestClient(application):
        assert service.ready is True

    service.close.assert_awaited_once()

    assert service.ready is False
    assert application.state.started is False
    assert application.state.rag_service is None


def test_initialization_failure_cleanup(
    application_and_service
):
    application, service, factory = application_and_service

    service.initialize.side_effect = RuntimeError(
        "RAG initialization failed."
    )

    with pytest.raises(
        RuntimeError,
        match="RAG initialization failed."
    ):
        with TestClient(application):
            pass

    service.close.assert_awaited_once()

    assert application.state.started is False
    assert application.state.rag_service is None


@pytest.fixture(autouse=True)
def mock_database_lifespan():
    with (
        patch(
            "app.main.initialize_database",
            new_callable=AsyncMock,
        ),
        patch(
            "app.main.close_database",
            new_callable=AsyncMock,
        ),
    ):
        yield
