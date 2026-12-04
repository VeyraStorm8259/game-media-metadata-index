"""Typed, envelope-first REST calls used by the media index service."""
from __future__ import annotations

import json
import os
import time
from typing import Any, Callable
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: Any, status: int) -> None:
        super().__init__(f"{code}: {detail}")
        self.code = code
        self.detail = detail
        self.status = status


class InfraiClient:
    def __init__(self, key: str | None = None, base_url: str = "https://api.infrai.cc") -> None:
        self.key = key or os.environ.get("INFRAI_API_KEY", "")
        self.base_url = base_url.rstrip("/")

    def _request(self, method: str, path: str, body: dict[str, Any] | None = None,
                 opener: Callable[[Request, int], Any] = urlopen) -> dict[str, Any]:
        data = json.dumps(body).encode() if body is not None else None
        request = Request(self.base_url + path, data=data, method=method,
                          headers={"Authorization": f"Bearer {self.key}", "Content-Type": "application/json"})
        for attempt in range(3):
            try:
                with opener(request, timeout=20) as response:
                    status = response.status
                    envelope = json.loads(response.read())
            except HTTPError as exc:
                status = exc.code
                envelope = json.loads(exc.read())
                if status == 429 and attempt < 2:
                    time.sleep(float(exc.headers.get("Retry-After", 2 ** attempt)))
                    continue
                if status >= 500:
                    raise InfraiError("transport", envelope, status) from exc
            except URLError as exc:
                raise InfraiError("transport", str(exc), 0) from exc
            if not envelope.get("ok"):
                error = envelope.get("error", {})
                raise InfraiError(str(error.get("code", "request_rejected")), error, status)
            return envelope.get("data", {})
        raise InfraiError("retry_exhausted", {}, 429)

    def image_metadata(self, image: dict[str, str]) -> dict[str, Any]:
        # The capability idiom is infrai.image.metadata; this client uses its REST path.
        return self._request("POST", "/v1/image/metadata", {"image": image})

    def ensure_bucket(self, name: str) -> dict[str, Any]:
        return self._request("POST", "/v1/storage/bucket/create", {"name": name})

    def list_objects(self, bucket: str) -> list[dict[str, Any]]:
        data = self._request("GET", f"/v1/storage/object/list/{bucket}")
        return list(data.get("items", []))
