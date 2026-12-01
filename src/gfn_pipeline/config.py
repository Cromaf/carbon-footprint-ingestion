"""Env-driven settings. The same code runs locally (ENV=local) and on AWS (ENV=aws)."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

try:  # python-dotenv is a dev convenience only; on AWS, env vars come from Lambda config.
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:  # pragma: no cover
    pass


# Requests use the short /types code; responses carry the long record name.
RECORD_BY_CODE: dict[str, str] = {
    "EFCtot": "EFConsTotGHA",  # Ecological Footprint of consumption, total, gha
    "EFCpc": "EFConsPerCap",  # same, per person, gha
}


@dataclass(frozen=True)
class Settings:
    env: str = "local"
    gfn_base_url: str = "https://api.footprintnetwork.org/v1/"
    # repr=False keeps the key out of logs and tracebacks that print the settings object.
    gfn_api_key: str = field(default="", repr=False)
    http_timeout_s: float = 30.0
    http_max_retries: int = 5
    start_year: int = 2010
    record_codes: tuple[str, ...] = tuple(RECORD_BY_CODE)
    local_data_dir: Path = Path("./data")
    duckdb_path: Path = Path("./data/warehouse.duckdb")
    s3_bucket: str = ""

    @classmethod
    def from_env(cls) -> Settings:
        return cls(
            env=os.getenv("ENV", "local"),
            gfn_base_url=os.getenv("GFN_BASE_URL", cls.gfn_base_url),
            gfn_api_key=os.getenv("GFN_API_KEY", ""),
            http_timeout_s=float(os.getenv("HTTP_TIMEOUT_S", cls.http_timeout_s)),
            http_max_retries=int(os.getenv("HTTP_MAX_RETRIES", cls.http_max_retries)),
            start_year=int(os.getenv("START_YEAR", cls.start_year)),
            local_data_dir=Path(os.getenv("LOCAL_DATA_DIR", cls.local_data_dir)),
            duckdb_path=Path(os.getenv("DUCKDB_PATH", cls.duckdb_path)),
            s3_bucket=os.getenv("S3_BUCKET", ""),
        )
