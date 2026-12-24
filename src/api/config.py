"""Environment variable configuration."""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from datetime import date


def _env(name: str, default: str = "") -> str:
    return os.getenv(name, default).strip()


@dataclass(frozen=True)
class Settings:
    app_env: str = "development"                 # development | test | production
    gcp_project: str = ""
    bq_location: str = "US"
    auth_mode: str = "google"                    # google | static
    google_audience: str = ""
    static_tokens_file: str = ""                 # JSON {token: email}   (solo AUTH_MODE=static)
    user_directory: str = "bigquery"             # bigquery | file
    users_file: str = ""                         # JSON [{email, rol, vkorgs}] (user_directory=file)
    audit_sink: str = "bigquery"                 # bigquery | log
    max_bytes_billed: int = 20 * 1024**3
    export_bucket: str = ""
    export_sync_max_rows: int = 50_000           # SPEC DR-5
    signed_url_minutes: int = 15
    fecha_corte_real: date = date(2026, 12, 16)  # SPEC §4.3
    fecha_min: date = date(2025, 1, 1)
    fecha_max: date = date(2027, 12, 31)
    forecast_max_horizon: int = 380              # ARCHITECTURE_PLAN A8
    cors_origins: tuple[str, ...] = field(default_factory=tuple)

    def validate(self) -> None:
        if self.auth_mode not in ("google", "static"):
            raise ValueError("AUTH_MODE debe ser google|static")
        if self.app_env == "production" and self.auth_mode == "static":
            raise ValueError("AUTH_MODE=static está prohibido en producción")
        if self.auth_mode == "google" and not self.google_audience:
            raise ValueError("GOOGLE_OAUTH_AUDIENCE es obligatorio con AUTH_MODE=google")
        if self.auth_mode == "static" and not self.static_tokens_file:
            raise ValueError("STATIC_TOKENS_FILE es obligatorio con AUTH_MODE=static")


def load_settings() -> Settings:
    s = Settings(
        app_env=_env("APP_ENV", "development"),
        gcp_project=_env("GCP_PROJECT_ID"),
        bq_location=_env("BQ_LOCATION", "US"),
        auth_mode=_env("AUTH_MODE", "google"),
        google_audience=_env("GOOGLE_OAUTH_AUDIENCE"),
        static_tokens_file=_env("STATIC_TOKENS_FILE"),
        user_directory=_env("USER_DIRECTORY", "bigquery"),
        users_file=_env("USERS_FILE"),
        audit_sink=_env("AUDIT_SINK", "bigquery"),
        max_bytes_billed=int(_env("BQ_MAX_BYTES_BILLED", str(20 * 1024**3))),
        export_bucket=_env("EXPORT_BUCKET"),
        cors_origins=tuple(o for o in _env("CORS_ORIGINS").split(",") if o),
    )
    s.validate()
    return s
