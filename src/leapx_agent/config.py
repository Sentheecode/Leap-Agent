from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "leapx-agent"
    app_env: str = "local"
    log_level: str = "INFO"

    llm_base_url: str = "http://127.0.0.1:8000/v1"
    llm_api_key: str = "EMPTY"
    llm_sql_model: str = "xiyansql-14b"
    llm_chat_model: str = "qwen3"
    llm_timeout_seconds: int = 60

    mysql_dsn: str = "mysql+pymysql://user:password@127.0.0.1:9030/database"
    sql_dry_run: bool = True
    sql_timeout_seconds: int = 30
    sql_max_rows: int = 500

    semantic_dir: Path = Field(default=Path("config/semantic"))
    model_policy_path: Path = Field(default=Path("config/model_policy.yaml"))
    feedback_dir: Path = Field(default=Path("data/feedback"))


@lru_cache
def get_settings() -> Settings:
    return Settings()
