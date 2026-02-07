"""
Scalable Configuration for Multi-Tenant Deployment.

Supports:
- Environment separation (dev / pilot / prod)
- Multiple database backends (Postgres + TimescaleDB, SQLite for dev)
- Multi-tenant isolation
- Cohort simulation settings
"""
from functools import lru_cache
from typing import Optional, Literal
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field


class ScalableSettings(BaseSettings):
    """
    Extended settings for scalable, multi-tenant deployment.
    
    Inherits all original settings and adds:
    - Environment management
    - TimescaleDB configuration
    - Tenant isolation settings
    - Cohort simulation limits
    """
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )
    
    # =========================================================================
    # Environment
    # =========================================================================
    environment: Literal["dev", "pilot", "prod"] = "dev"
    
    @property
    def is_production(self) -> bool:
        return self.environment == "prod"
    
    @property
    def is_development(self) -> bool:
        return self.environment == "dev"
    
    # =========================================================================
    # API Settings
    # =========================================================================
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    api_debug: bool = Field(default=False)
    api_workers: int = 4  # For production
    secret_key: str = "change-me-in-production-min-32-characters"
    
    @property
    def effective_debug(self) -> bool:
        """Debug is only allowed in dev/pilot."""
        return self.api_debug and not self.is_production
    
    # =========================================================================
    # Primary Database (PostgreSQL + TimescaleDB)
    # =========================================================================
    use_sqlite: bool = True  # Dev only
    
    postgres_host: str = "localhost"
    postgres_port: int = 5432
    postgres_user: str = "twin_admin"
    postgres_password: str = "twin_secure_pwd_2024"
    postgres_db: str = "human_twin_db"
    
    # Connection pooling
    db_pool_size: int = 10
    db_max_overflow: int = 20
    db_pool_timeout: int = 30
    
    @property
    def database_url(self) -> str:
        if self.use_sqlite and self.is_development:
            return "sqlite+aiosqlite:///./human_twin.db"
        return f"postgresql+asyncpg://{self.postgres_user}:{self.postgres_password}@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
    
    @property
    def database_url_sync(self) -> str:
        if self.use_sqlite and self.is_development:
            return "sqlite:///./human_twin.db"
        return f"postgresql://{self.postgres_user}:{self.postgres_password}@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
    
    # =========================================================================
    # TimescaleDB (Time-Series Data)
    # =========================================================================
    timescale_enabled: bool = False  # Requires Postgres with TimescaleDB extension
    timescale_chunk_interval: str = "7 days"  # Chunk size for hypertables
    timescale_compression_after: str = "30 days"  # Compress old data
    timescale_retention_period: str = "365 days"  # Data retention
    
    # =========================================================================
    # Database Schemas (Logical Separation)
    # =========================================================================
    schema_twin_state: str = "twin_state"  # Time-series data
    schema_clinical_knowledge: str = "clinical_knowledge"  # Drug, disease data
    schema_simulation: str = "simulation"  # Simulation outputs
    schema_tenant: str = "tenant"  # Multi-tenant data
    
    # =========================================================================
    # MongoDB (Document Store)
    # =========================================================================
    mongodb_url: str = "mongodb://twin_admin:twin_secure_pwd_2024@localhost:27017"
    mongodb_db: str = "health_documents"
    
    # =========================================================================
    # Redis (Cache & Pub/Sub)
    # =========================================================================
    redis_url: str = "redis://localhost:6379"
    redis_cache_ttl: int = 3600  # 1 hour default cache
    
    # =========================================================================
    # Multi-Tenant Settings
    # =========================================================================
    tenant_isolation_enabled: bool = True
    default_organization_id: Optional[str] = None  # For legacy data
    max_twins_per_organization: int = 10000
    max_projects_per_organization: int = 100
    
    # =========================================================================
    # Cohort Simulation Settings
    # =========================================================================
    cohort_max_twins: int = 1000  # Max twins per cohort simulation
    cohort_parallel_workers: int = 4  # Parallel simulation workers
    cohort_batch_size: int = 50  # Twins per batch
    cohort_result_retention_days: int = 90  # Keep results for 90 days
    
    # =========================================================================
    # External Services
    # =========================================================================
    kafka_bootstrap_servers: str = "localhost:29092"
    fhir_base_url: str = "http://localhost:8080/fhir"
    keycloak_url: str = "http://localhost:8081"
    keycloak_realm: str = "human-twin"
    keycloak_client_id: str = "twin-api"
    orthanc_url: str = "http://localhost:8042"
    orthanc_user: str = "twin_admin"
    orthanc_password: str = "twin_secure_pwd_2024"
    
    # =========================================================================
    # Google Fit OAuth
    # =========================================================================
    google_fit_client_id: Optional[str] = None
    google_fit_client_secret: Optional[str] = None
    google_fit_redirect_uri: str = "http://localhost:8000/api/v1/wearables/google-fit/callback"
    
    # =========================================================================
    # External APIs
    # =========================================================================
    usda_api_key: str = "DEMO_KEY"
    
    # =========================================================================
    # Observability
    # =========================================================================
    log_level: str = "INFO"
    log_format: str = "json"  # json or text
    metrics_enabled: bool = True
    tracing_enabled: bool = False
    tracing_endpoint: Optional[str] = None  # OTLP endpoint


@lru_cache
def get_scalable_settings() -> ScalableSettings:
    """Get cached scalable settings instance."""
    return ScalableSettings()


scalable_settings = get_scalable_settings()
