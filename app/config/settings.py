from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables or .env."""

    app_name: str = "Financial Document Management System"
    database_url: str = "sqlite:///./financial_docs.db"
    secret_key: str = "change-this-secret-key"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 60
    upload_dir: str = "uploads"
    chroma_dir: str = "chroma_db"
    embedding_model_name: str = "sentence-transformers/all-MiniLM-L6-v2"
    mistral_api_key: str = "your-mistral-api-key"
    mistral_model_name: str = "mistral-small-latest"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")


settings = Settings()
