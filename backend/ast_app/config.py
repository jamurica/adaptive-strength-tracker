from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="AST_",
        env_file=ROOT_DIR / ".env",
        env_file_encoding="utf-8-sig",
        extra="ignore",
    )

    database_url: str = "sqlite:///./.ast-local/ast.sqlite3"
    frontend_origins: tuple[str, ...] = ("http://127.0.0.1:5173", "http://localhost:5173")
    # Body-mass matching: the latest measurement on or before the training date, at most this
    # many days earlier. Analytics report missing data when none qualifies.
    body_mass_max_age_days: int = Field(default=30, ge=0, le=365)
