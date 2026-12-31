"""Explicit process configuration; no implicit .env loading."""

from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit
import os

from pydantic import BaseModel, ConfigDict, Field, SecretStr, field_validator


class Settings(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)

    root: Path = Path(__file__).resolve().parents[3]
    database_path: Path = Path("backend/data/fin.sqlite3")
    manifest_path: Path = Path("shared/deployments/anvil.json")
    rpc_url: SecretStr = SecretStr("http://127.0.0.1:8545")
    rpc_timeout: float = Field(default=10, gt=0, le=60)
    rpc_attempts: int = Field(default=3, ge=1, le=5)
    busy_timeout_ms: int = Field(default=5000, ge=1, le=60000)
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"
    confirmations: int = Field(default=6, ge=0)
    batch_size: int = Field(default=100, ge=1, le=2000)
    cors_origins: str = ""
    api_requests_per_minute: int = Field(default=120, ge=1, le=10000)
    cursor_secret: SecretStr | None = Field(default=None, repr=False)

    @field_validator("cors_origins")
    @classmethod
    def valid_origins(cls, value: str) -> str:
        for origin in filter(None, (part.strip() for part in value.split(","))):
            url = urlsplit(origin)
            if (
                url.scheme not in ("http", "https")
                or not url.hostname
                or url.path
                or url.query
                or url.fragment
                or url.username
                or "*" in origin
            ):
                raise ValueError("CORS requires explicit HTTP(S) origins")
            _ = url.port
        return value

    @field_validator("cursor_secret")
    @classmethod
    def valid_cursor_secret(cls, value: SecretStr | None) -> SecretStr | None:
        if value is not None and len(value.get_secret_value().encode()) < 32:
            raise ValueError("cursor secret must be at least 32 bytes")
        return value

    @field_validator("rpc_url")
    @classmethod
    def valid_rpc_url(cls, value: SecretStr) -> SecretStr:
        try:
            url = urlsplit(value.get_secret_value())
            if url.scheme in ("http", "https") and url.hostname and not url.fragment:
                _ = url.port
                return value
        except ValueError:
            pass
        raise ValueError("RPC URL must be an HTTP(S) endpoint without a fragment")

    @classmethod
    def from_env(cls) -> "Settings":
        return cls.model_validate(
            {
                field: os.environ[key]
                for field in cls.model_fields
                if (key := f"FIN_{field.upper()}") in os.environ
            }
        )

    @property
    def database(self) -> Path:
        return (self.root / self.database_path).resolve()

    @property
    def manifest(self) -> Path:
        return (self.root / self.manifest_path).resolve()
