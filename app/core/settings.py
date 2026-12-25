import os

from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


ROOT_DIR = Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class Settings:
    qdrant_url: str
    ollama_base_url: str
    esco_data_file: Path
    cors_origins: tuple[str, ...]


def load_settings() -> Settings:
    load_dotenv(ROOT_DIR / ".env", override=False)

    default_origins = (
        "http://localhost:5173,"
        "http://127.0.0.1:5173,"
        "http://localhost:3000,"
        "http://127.0.0.1:3000"
    )

    origins = tuple(
        origin.strip()
        for origin in os.getenv(
            "CORS_ORIGINS", default_origins
        ).split(",")
        if origin.strip()
    )

    if not origins or "*" in origins:
        raise ValueError("Invalid CORS origins.")

    data_file = Path(
        os.getenv(
            "ESCO_DATA_FILE",
            "data/processed/esco_documents_clean.json",
        )
    )

    if not data_file.is_absolute():
        data_file = ROOT_DIR / data_file

    return Settings(
        qdrant_url=os.getenv(
            "QDRANT_URL",
            "http://localhost:6333",
        ).rstrip("/"),
        ollama_base_url=os.getenv(
            "OLLAMA_BASE_URL",
            "http://localhost:11434",
        ).rstrip("/"),
        esco_data_file=data_file,
        cors_origins=origins,
    )


settings = load_settings()
