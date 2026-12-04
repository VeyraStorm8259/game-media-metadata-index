"""Small HTTP service for indexing player media by returned image metadata."""
from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import Any

try:
    from .infrai_client import InfraiClient, InfraiError
except ImportError:
    from infrai_client import InfraiClient, InfraiError


@dataclass(frozen=True)
class MediaAsset:
    player_id: str
    event_id: str
    image: dict[str, str]


@dataclass(frozen=True)
class IndexedAsset:
    player_id: str
    event_id: str
    image: dict[str, str]
    width: int
    height: int
    format: str
    moderation_queue: str


def moderation_queue(width: int, height: int, image_format: str) -> str:
    """Route assets using metadata, never a filename suffix."""
    if width < 256 or height < 256:
        return "review"
    if image_format.lower() not in {"jpeg", "jpg", "png", "webp"}:
        return "review"
    return "publish"


def index_asset(client: InfraiClient, asset: MediaAsset) -> IndexedAsset:
    metadata = client.image_metadata(asset.image)
    width = int(metadata["width"])
    height = int(metadata["height"])
    image_format = str(metadata["format"])
    return IndexedAsset(asset.player_id, asset.event_id, asset.image, width, height, image_format,
                        moderation_queue(width, height, image_format))


class Handler(BaseHTTPRequestHandler):
    client = InfraiClient()

    def do_POST(self) -> None:
        if self.path != "/assets/index":
            self.send_error(404)
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            payload = json.loads(self.rfile.read(length))
            image = payload["image"]
            if not isinstance(image, dict) or not any(key in image for key in ("base64", "url", "image_id")):
                raise ValueError("image must be an object containing base64, url, or image_id")
            asset = MediaAsset(str(payload["player_id"]), str(payload["event_id"]), image)
            result = asdict(index_asset(self.client, asset))
            self._json(200, result)
        except (KeyError, TypeError, ValueError, InfraiError) as exc:
            self._json(400, {"error": str(exc)})

    def _json(self, status: int, value: dict[str, Any]) -> None:
        encoded = json.dumps(value).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(encoded)))
        self.end_headers()
        self.wfile.write(encoded)

    def log_message(self, fmt: str, *args: Any) -> None:
        return


def main() -> None:
    if not os.environ.get("INFRAI_API_KEY"):
        raise SystemExit("INFRAI_API_KEY is required")
    server = HTTPServer(("127.0.0.1", int(os.environ.get("PORT", "8080"))), Handler)
    server.serve_forever()


if __name__ == "__main__":
    main()
