from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application configuration loaded from environment variables."""

    app_name: str = "ExperimentIQ — Marketing A/B Testing & Causal Analytics Platform"
    database_url: str = "sqlite:///./ab_testing.db"
    dataset_path: str = "./data/hillstrom.csv"
    auto_ingest_on_startup: bool = True
    expected_treatment_ratio: float = 0.5
    alpha: float = 0.05
    target_power: float = 0.80
    practical_lift_threshold: float = 0.001  # 0.10 percentage points (10 bps)
    min_segment_sample_size: int = 200
    cors_origins: list[str] = ["*"]

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
