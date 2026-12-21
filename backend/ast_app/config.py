from decimal import Decimal
from pathlib import Path
from typing import Self

from pydantic import Field, model_validator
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
    # Muscle map colors, in weighted sets per week: moderate from this value up to and including
    # the next one, high above it. A volume heuristic, not a fatigue or recovery limit.
    # Values are compared as shown, to 0.01, so the limits have at most two decimal places.
    muscle_map_moderate_from: Decimal = Field(default=Decimal(10), gt=0, le=1000, decimal_places=2)
    muscle_map_high_above: Decimal = Field(default=Decimal(20), gt=0, le=1000, decimal_places=2)

    @model_validator(mode="after")
    def check_muscle_map_thresholds(self) -> Self:
        if self.muscle_map_high_above < self.muscle_map_moderate_from:
            raise ValueError(
                "AST_MUSCLE_MAP_HIGH_ABOVE cannot be lower than AST_MUSCLE_MAP_MODERATE_FROM."
            )
        return self
