"""GFN API client: basic auth, timeouts, retries with exponential backoff.

The client returns parsed JSON exactly as the API sent it. Shaping happens in transform.py.
"""

from __future__ import annotations

import logging
import time
from collections.abc import Iterable
from typing import Any

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from gfn_pipeline.config import Settings

log = logging.getLogger(__name__)

# GFN uses HTTP basic auth: any username, API key as password.
_AUTH_USER = "any"


class GFNAPIError(RuntimeError):
    """Raised when the GFN API returns an unusable response."""


class GFNClient:
    def __init__(self, settings: Settings, session: requests.Session | None = None) -> None:
        if not settings.gfn_api_key:
            raise GFNAPIError("GFN_API_KEY is not set (use .env locally, Secrets Manager on AWS).")
        self._base_url = settings.gfn_base_url.rstrip("/") + "/"
        self._timeout = settings.http_timeout_s
        self._session = session or _build_session(settings.http_max_retries)
        self._session.auth = (_AUTH_USER, settings.gfn_api_key)

    # --- Endpoints -----------------------------------------------------------------------

    def get_years(self) -> Any:
        return self._get("years")

    def get_countries(self) -> Any:
        return self._get("countries")

    def get_types(self) -> Any:
        return self._get("types")

    def get_data(
        self,
        year: int,
        codes: Iterable[str],
        countries: str | Iterable[str | int] = "all",
    ) -> Any:
        """GET /data/{countries}/{year}/{code[,code]} for a single year.

        One year per call on purpose: `all/all` works but is undocumented, and per-year
        requests stay small (~306 rows) and map to a Step Functions Map fan-out.
        `codes` are /types short codes (EFCtot, EFCpc); record names like EFConsTotGHA -> 400.
        """
        path = f"data/{_csv(countries)}/{int(year)}/{_csv(codes)}"
        return self._get(path)

    # --- Internals -----------------------------------------------------------------------

    def _get(self, path: str) -> Any:
        url = self._base_url + path
        started = time.monotonic()
        resp = self._session.get(url, timeout=self._timeout)
        duration_ms = round((time.monotonic() - started) * 1000)
        # The URL never contains the key (it travels in the Authorization header), so it is safe to log.
        log.info(
            "gfn_request", extra={"path": path, "status": resp.status_code, "ms": duration_ms}
        )
        # Observed: missing credentials -> 403 (not 401). Treat both as auth failures.
        if resp.status_code in (401, 403):
            raise GFNAPIError(f"{resp.status_code} for /{path}: check GFN_API_KEY.")
        resp.raise_for_status()
        try:
            return resp.json()
        except ValueError as exc:
            raise GFNAPIError(f"Non-JSON response for /{path}: {resp.text[:200]!r}") from exc


def _build_session(max_retries: int) -> requests.Session:
    """Session that retries transient failures with exponential backoff (1s, 2s, 4s, ...)."""
    retry = Retry(
        total=max_retries,
        backoff_factor=1.0,
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=frozenset({"GET"}),
        respect_retry_after_header=True,
        raise_on_status=False,
    )
    session = requests.Session()
    session.mount("https://", HTTPAdapter(max_retries=retry))
    session.headers.update({"Accept": "application/json"})
    return session


def _csv(value: str | Iterable[str | int]) -> str:
    if isinstance(value, str):
        return value
    return ",".join(str(v) for v in value)
