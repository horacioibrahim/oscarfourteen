"""
Application configuration via Pydantic Settings.
Reads from environment variables / .env file.
"""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Global application settings."""

    # --- App ---
    APP_NAME: str = "ScaffoldAi"
    APP_ENV: str = "development"
    APP_DEBUG: bool = True

    # --- CORS ---
    CORS_ORIGINS: str = "http://localhost:3000,http://localhost:5173"

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",")]

    # --- PostgreSQL ---
    DATABASE_URL: str = "postgresql+asyncpg://scaffold:scaffold123@localhost:5432/scaffold_db"

    @property
    def database_url_sync(self) -> str:
        return self.DATABASE_URL.replace("+asyncpg", "")

    # --- MongoDB ---
    MONGO_URL: str = "mongodb://scaffold:scaffold123@localhost:27017/scaffold_db?authSource=admin"
    MONGO_DB: str = "scaffold_db"

    # --- Redis ---
    REDIS_URL: str = "redis://localhost:6379/0"

    # --- MinIO ---
    MINIO_ENDPOINT: str = "localhost:9000"
    MINIO_USER: str = "scaffold"
    MINIO_PASSWORD: str = "scaffold123"
    MINIO_BUCKET_DOCUMENTS: str = "documents"
    MINIO_USE_SSL: bool = False

    # --- JWT ---
    JWT_SECRET_KEY: str = "dev-secret-key-do-not-use-in-production"
    JWT_ALGORITHM: str = "HS256"
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    JWT_REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # --- AI ---
    OPENAI_API_KEY: str = ""
    ANTHROPIC_API_KEY: str = ""
    LITELLM_MODEL_DEFAULT: str = "gpt-4o-mini"

    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()
