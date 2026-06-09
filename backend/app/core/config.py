from functools import lru_cache

from typing import Literal

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


ENV_FILE_CONFIG = SettingsConfigDict(
    env_file=".env",
    env_file_encoding="utf-8",
    extra="ignore",
)


class Settings(BaseSettings):
    app_env: str = "development"
    api_host: str = "127.0.0.1"
    api_port: int = 8000
    frontend_origin: str = "http://localhost:5173"
    wildfire_model_artifact_dir: str = "artifacts/wildfire"
    wildfire_model_pipeline_filename: str = (
        "lr_fire_risk_pipeline_with_drought.joblib"
    )
    wildfire_model_feature_columns_filename: str = (
        "lr_fire_risk_feature_columns_with_drought.json"
    )
    wildfire_model_meta_filename: str = (
        "lr_fire_risk_meta_with_drought.json"
    )
    wildfire_real_inference_enabled: bool = False
    wildfire_default_api_model_mode: Literal["mock"] = "mock"

    model_config = ENV_FILE_CONFIG


class SupabaseSettings(BaseSettings):
    supabase_url: str
    supabase_key: SecretStr
    supabase_anon_key: SecretStr | None = None

    model_config = ENV_FILE_CONFIG


@lru_cache
def get_supabase_settings() -> SupabaseSettings:
    return SupabaseSettings()


settings = Settings()

