import os
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="allow")

    PROJECT_NAME: str = "FinDoc AI"
    API_V1_STR: str = "/api/v1"
    SECRET_KEY: str = os.getenv("SECRET_KEY", "findoc-ai-dev-secret-key-change-in-production")

    # Comma-separated CORS origins (e.g. "https://findoc.vercel.app,http://localhost:5173") or "*"
    CORS_ORIGINS: str = os.getenv("CORS_ORIGINS", "*")

    # Database - Default to SQLite for zero-config local run, or PostgreSQL when configured
    BASE_DIR: Path = Path(__file__).resolve().parent.parent
    DATABASE_URL: str = os.getenv("DATABASE_URL", f"sqlite:///{BASE_DIR}/findoc_dev.db")

    # Document Storage
    STORAGE_DIR: Path = Path(os.getenv("STORAGE_DIR", str(BASE_DIR / "storage")))
    MAX_FILE_SIZE_MB: int = 25
    ALLOWED_EXTENSIONS: list[str] = [".pdf", ".png", ".jpg", ".jpeg", ".txt"]

    # AI Providers
    JEV_API_KEY: str = os.getenv("JEV_API_KEY", "")
    JEV_BASE_URL: str = os.getenv("JEV_BASE_URL", "https://api.beatapi.io/v1")
    BEATAPI_API_KEY: str = os.getenv("BEATAPI_API_KEY", "")
    DEFAULT_CLASSIFIER: str = os.getenv("DEFAULT_CLASSIFIER", "mock-jev")  # mock-jev, jev, llm, rules

    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")

    # ChromaDB Vector Store
    CHROMA_PERSIST_DIR: str = os.getenv("CHROMA_PERSIST_DIR", str(BASE_DIR / "chroma_data"))

    # Enterprise Java Policy Microservice
    POLICY_SERVICE_URL: str = os.getenv(
        "POLICY_SERVICE_URL",
        "http://localhost:8082/api/v1/business/policy/evaluate"
    )

    @property
    def cors_origins_list(self) -> list[str]:
        raw = (self.CORS_ORIGINS or "*").strip()
        if raw == "*":
            return ["*"]
        return [origin.strip() for origin in raw.split(",") if origin.strip()]

settings = Settings()
settings.STORAGE_DIR.mkdir(parents=True, exist_ok=True)
Path(settings.CHROMA_PERSIST_DIR).mkdir(parents=True, exist_ok=True)
