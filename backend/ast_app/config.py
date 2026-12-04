from pathlib import Path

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
