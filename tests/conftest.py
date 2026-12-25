"""Configuration de test hermetique, chargee avant tout import de app."""

import os
import sys
from types import ModuleType
from unittest.mock import AsyncMock, MagicMock

import pytest

# Affectation forcee : ces valeurs l'emportent sur le fichier .env local,
# car load_dotenv() ne remplace pas les variables deja definies.
os.environ.update(
    {
        "POSTGRES_USER": "pathforge_test",
        "POSTGRES_PASSWORD": "admin",
        "POSTGRES_HOST": "127.0.0.1",
        "POSTGRES_PORT": "1",
        "POSTGRES_DB": "pathforge_test",
        "QDRANT_URL": "http://localhost:6333",
        "OLLAMA_BASE_URL": "http://localhost:11434",
        "ESCO_DATA_FILE": "data/processed/esco_documents_clean.json",
        "CORS_ORIGINS": (
            "http://localhost:5173,http://127.0.0.1:5173,"
            "http://localhost:3000,http://127.0.0.1:3000"
        ),
    }
)

# Faux module : ni torch ni les poids des modeles ne sont charges.
_fake_sentence_transformers = ModuleType("sentence_transformers")
_fake_sentence_transformers.SentenceTransformer = MagicMock(name="SentenceTransformer")
_fake_sentence_transformers.CrossEncoder = MagicMock(name="CrossEncoder")
sys.modules["sentence_transformers"] = _fake_sentence_transformers


@pytest.fixture(autouse=True)
def isolate_database_lifespan(monkeypatch):
    """Empeche le lifespan FastAPI de contacter un vrai PostgreSQL."""
    import app.main

    monkeypatch.setattr(app.main, "initialize_database", AsyncMock())
    monkeypatch.setattr(app.main, "close_database", AsyncMock())
