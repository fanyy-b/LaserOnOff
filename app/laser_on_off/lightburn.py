"""Minimal LightBurn REST API client."""
from __future__ import annotations

import hashlib
import hmac
import time
from typing import Any

import requests


class LightBurnError(RuntimeError):
    """Raised when LightBurn returns an invalid or unavailable response."""


class LightBurnClient:
    def __init__(self, base_url: str, secret: str, timeout: float = 3.0):
        self.base_url = base_url.rstrip("/")
        self.secret = secret
        self.timeout = timeout
        self.session = requests.Session()

    def _token(self) -> str:
        # Official LightBurn scheme: hex(HMAC-SHA256(secret, floor(unix_time / 60))).
        minute_bucket = str(int(time.time() // 60)).encode("ascii")
        return hmac.new(
            self.secret.encode("utf-8"), minute_bucket, hashlib.sha256
        ).hexdigest()

    def _get(self, path: str) -> dict[str, Any]:
        try:
            response = self.session.get(
                f"{self.base_url}{path}",
                headers={"Authorization": f"Bearer {self._token()}"},
                timeout=self.timeout,
            )
            response.raise_for_status()
            payload = response.json()
        except (requests.RequestException, ValueError) as exc:
            raise LightBurnError(str(exc)) from exc
        if not isinstance(payload, dict):
            raise LightBurnError("LightBurn API response is not a JSON object")
        return payload

    def snapshot(self) -> tuple[str, float | None]:
        payload = self._get("/api/events/poll")
        job = payload.get("job")
        if not isinstance(job, dict):
            raise LightBurnError("API response does not contain job object")
        state = job.get("state")
        if state not in {"idle", "running", "paused"}:
            raise LightBurnError(f"Unknown or missing job.state: {state!r}")
        progress = job.get("progress")
        if progress is not None:
            try:
                progress = float(progress)
            except (TypeError, ValueError) as exc:
                raise LightBurnError("job.progress is not numeric") from exc
            if not 0 <= progress <= 100:
                raise LightBurnError(f"job.progress out of range: {progress}")
        return state, progress
