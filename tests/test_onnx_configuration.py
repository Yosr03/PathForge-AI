from unittest.mock import MagicMock

import pytest

from app.services import inference


def test_onnx_minilm_configuration(monkeypatch, tmp_path):
    monkeypatch.setenv("PATHFORGE_INFERENCE", "onnx")
    monkeypatch.setenv("ONNX_MODEL_DIR", str(tmp_path))
    monkeypatch.setenv("PATHFORGE_RERANK_MAX_LENGTH", "512")

    factory = MagicMock()

    monkeypatch.setattr(
        inference,
        "OnnxReranker",
        factory,
    )

    result = inference.CrossEncoder("cross-encoder/ms-marco-MiniLM-L-6-v2")

    factory.assert_called_once_with(
        tmp_path / "minilm",
        max_length=512,
    )

    assert result is factory.return_value


def test_onnx_bge_configuration(monkeypatch, tmp_path):
    monkeypatch.setenv("PATHFORGE_INFERENCE", "onnx")
    monkeypatch.setenv("ONNX_MODEL_DIR", str(tmp_path))

    factory = MagicMock()

    monkeypatch.setattr(
        inference,
        "OnnxReranker",
        factory,
    )

    inference.CrossEncoder("BAAI/bge-reranker-base")

    factory.assert_called_once_with(
        tmp_path / "bge-reranker-base",
        max_length=512,
    )


def test_onnx_invalid_reranker(monkeypatch):
    monkeypatch.setenv("PATHFORGE_INFERENCE", "onnx")

    with pytest.raises(ValueError):
        inference.CrossEncoder("unknown-model")


def test_onnx_invalid_context_length(monkeypatch):
    monkeypatch.setenv("PATHFORGE_INFERENCE", "onnx")
    monkeypatch.setenv("PATHFORGE_RERANK_MAX_LENGTH", "0")

    with pytest.raises(ValueError):
        inference.CrossEncoder("cross-encoder/ms-marco-MiniLM-L-6-v2")
