from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from fastapi.testclient import TestClient

from app.main import create_app

from app.core.dependencies import (
    RAGServiceDep,
    LLMServiceDep,
)


@pytest.fixture
def application_and_services():

    rag = MagicMock()
    rag.ready = True
    rag.initialize = AsyncMock()
    rag.close = AsyncMock()

    llm = MagicMock()
    llm.ready = True
    llm.close = AsyncMock()

    rag_factory = MagicMock(return_value=rag)
    llm_factory = MagicMock(return_value=llm)

    application = create_app(
        rag_service_factory=rag_factory,
        llm_service_factory=llm_factory,
    )

    @application.get("/test-services")
    async def get_services(
        rag_service: RAGServiceDep,
        llm_service: LLMServiceDep,
    ):
        return {
            "rag_ready": rag_service.ready,
            "llm_ready": llm_service.ready,
            "rag_id": id(rag_service),
            "llm_id": id(llm_service),
        }

    return (
        application,
        rag,
        llm,
        rag_factory,
        llm_factory,
    )


def test_both_services_initialized(
    application_and_services
):
    app, rag, llm, rf, lf = application_and_services

    with TestClient(app):

        assert app.state.started is True
        assert app.state.rag_service is rag
        assert app.state.llm_service is llm

        rf.assert_called_once()
        lf.assert_called_once()

        rag.initialize.assert_awaited_once()


def test_both_dependencies_injected(
    application_and_services
):
    app, rag, llm, rf, lf = application_and_services

    with TestClient(app) as client:

        response = client.get("/test-services")

        assert response.status_code == 200

        data = response.json()

        assert data["rag_ready"] is True
        assert data["llm_ready"] is True
        assert data["rag_id"] == id(rag)
        assert data["llm_id"] == id(llm)


def test_shared_llm_instance(
    application_and_services
):
    app, rag, llm, rf, lf = application_and_services

    with TestClient(app) as client:

        first = client.get("/test-services")
        second = client.get("/test-services")

        assert first.status_code == 200
        assert second.status_code == 200

        assert (
            first.json()["llm_id"]
            == second.json()["llm_id"]
        )

        lf.assert_called_once()


def test_unavailable_llm(
    application_and_services
):
    app, rag, llm, rf, lf = application_and_services

    with TestClient(app) as client:

        llm.ready = False

        response = client.get("/test-services")

        assert response.status_code == 503

        assert (
            response.json()["error"]["message"]
            == "LLM service is not available."
        )


def test_missing_llm(
    application_and_services
):
    app, rag, llm, rf, lf = application_and_services

    with TestClient(app) as client:

        app.state.llm_service = None

        response = client.get("/test-services")

        assert response.status_code == 503


def test_both_services_closed(
    application_and_services
):
    app, rag, llm, rf, lf = application_and_services

    with TestClient(app):
        assert app.state.started is True

    rag.close.assert_awaited_once()
    llm.close.assert_awaited_once()

    assert app.state.started is False
    assert app.state.rag_service is None
    assert app.state.llm_service is None


def test_llm_creation_failure_cleanup(
    application_and_services
):
    app, rag, llm, rf, lf = application_and_services

    lf.side_effect = RuntimeError(
        "LLM creation failed."
    )

    with pytest.raises(
        RuntimeError,
        match="LLM creation failed.",
    ):
        with TestClient(app):
            pass

    rag.close.assert_awaited_once()
    llm.close.assert_not_awaited()

    assert app.state.started is False
    assert app.state.rag_service is None
    assert app.state.llm_service is None


def test_llm_close_failure_still_closes_rag(
    application_and_services
):
    app, rag, llm, rf, lf = application_and_services

    llm.close.side_effect = RuntimeError(
        "LLM shutdown failed."
    )

    with pytest.raises(
        RuntimeError,
        match="LLM shutdown failed.",
    ):
        with TestClient(app):
            pass

    rag.close.assert_awaited_once()
    llm.close.assert_awaited_once()

    assert app.state.started is False
    assert app.state.rag_service is None
    assert app.state.llm_service is None


def test_shutdown_order(
    application_and_services
):
    app, rag, llm, rf, lf = application_and_services

    events = []

    async def close_llm():
        events.append("llm")

    async def close_rag():
        events.append("rag")

    llm.close.side_effect = close_llm
    rag.close.side_effect = close_rag

    with TestClient(app):
        pass

    assert events == ["llm", "rag"]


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
