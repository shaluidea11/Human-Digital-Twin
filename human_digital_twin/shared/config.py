"""
Shared configuration settings for the Human Digital Twin Platform.
Uses Pydantic Settings for environment variable management.
"""
from functools import lru_cache
from typing import Optional
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )
    
    # API Settings
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    api_debug: bool = False
    secret_key: str = "change-me-in-production-min-32-characters"
    
    # Database Selection
    use_sqlite: bool = True

    # PostgreSQL
    postgres_host: str = "localhost"
    postgres_port: int = 5432
    postgres_user: str = "twin_admin"
    postgres_password: str = "twin_secure_pwd_2024"
    postgres_db: str = "human_twin_db"
    
    @property
    def database_url(self) -> str:
        if self.use_sqlite:
            return "sqlite+aiosqlite:///./human_twin.db"
        return f"postgresql+asyncpg://{self.postgres_user}:{self.postgres_password}@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
    
    @property
    def database_url_sync(self) -> str:
        if self.use_sqlite:
            return "sqlite:///./human_twin.db"
        return f"postgresql://{self.postgres_user}:{self.postgres_password}@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
    
    # MongoDB
    mongodb_url: str = "mongodb://twin_admin:twin_secure_pwd_2024@localhost:27017"
    mongodb_db: str = "health_documents"
    
    # Redis
    redis_url: str = "redis://localhost:6379"
    
    # Kafka
    kafka_bootstrap_servers: str = "localhost:29092"
    
    # FHIR Server
    fhir_base_url: str = "http://localhost:8080/fhir"
    
    # Keycloak
    keycloak_url: str = "http://localhost:8081"
    keycloak_realm: str = "human-twin"
    keycloak_client_id: str = "twin-api"
    
    # Orthanc DICOM
    orthanc_url: str = "http://localhost:8042"
    orthanc_user: str = "twin_admin"
    orthanc_password: str = "twin_secure_pwd_2024"
    
    # Google Fit OAuth
    google_fit_client_id: Optional[str] = None
    google_fit_client_secret: Optional[str] = None
    google_fit_redirect_uri: str = "http://localhost:8000/api/v1/wearables/google-fit/callback"
    
    # External APIs
    usda_api_key: str = "DEMO_KEY"


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()


settings = get_settings()
