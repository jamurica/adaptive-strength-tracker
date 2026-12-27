from decimal import Decimal
from pathlib import Path
from typing import Literal, Self

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from ast_app.domain import ProfileName

ROOT_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="AST_",
        env_file=ROOT_DIR / ".env",
        env_file_encoding="utf-8-sig",
        extra="ignore",
    )

    # Hosted mode (hosting.py) is a deliberate choice of a server. Everything else is local.
    mode: Literal["local", "hosted"] = "local"
    public_url: str | None = None
    static_dir: Path = ROOT_DIR / "frontend" / "dist"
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
    # Size of a proposed workout without a choice on the page. None follows the last workouts.
    default_exercises: int | None = Field(default=None, ge=1, le=10)
    default_sets: int | None = Field(default=None, ge=1, le=6)
    # What a workout keeps in a lighter week, in percent of the ordinary load and sets. Only the
    # owner starts such a week. The shares are a heuristic (METHODOLOGY, "A lighter week").
    lighter_load_percent: int = Field(default=90, ge=50, le=95)
    lighter_sets_percent: int = Field(default=60, ge=30, le=80)

    # The profile of an owner who has not chosen one. Hybrid changes nothing (planning/profiles.py).
    training_profile: ProfileName = ProfileName.HYBRID

    @model_validator(mode="after")
    def check_mode(self) -> Self:
        # Somebody meant to publish AST. Starting it as a local one would hide the mistake.
        if self.mode == "local" and self.public_url:
            raise ValueError("AST_PUBLIC_URL needs AST_MODE=hosted. Remove it for local use.")
        return self

    @model_validator(mode="after")
    def check_muscle_map_thresholds(self) -> Self:
        if self.muscle_map_high_above < self.muscle_map_moderate_from:
            raise ValueError(
                "AST_MUSCLE_MAP_HIGH_ABOVE cannot be lower than AST_MUSCLE_MAP_MODERATE_FROM."
            )
        return self
