from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

# backend/ folder: config.py -> core -> app -> backend
BACKEND_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    google_api_key: str
    chat_model: str
    transcript_languages: list[str] = ["en"]
    chunk_size : int = 1000
    chunk_overlap : int = 200
    embedding_model: str = "gemini-embedding-001"
    chroma_dir: Path = BACKEND_DIR / "data" / "chroma"
    collection_name: str = "transcript_chunks"


    model_config = SettingsConfigDict(
        env_file=BACKEND_DIR / ".env",
        extra="ignore",
    )


settings = Settings()