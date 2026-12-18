"""Localhost runner for url-shortener (serves index.html, error.html, and Lambda handlers)."""

from __future__ import annotations

import json
import os
import sys
import types
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

BASE_DIR = Path(__file__).resolve().parent
PORT = int(os.getenv("PORT", "8000"))

# Lightweight in-memory DynamoDB shim so create_url.py and redirect_url.py run locally
# without AWS credentials or extra package installs.
_STORE: dict[str, dict[str, str]] = {}


class _InMemoryTable:
    def __init__(self, name: str) -> None:
        self.name = name

    def put_item(self, Item: dict[str, str]) -> dict:  # noqa: N803
        _STORE[Item["short_id"]] = dict(Item)
        return {"ResponseMetadata": {"HTTPStatusCode": 200}}

    def get_item(self, Key: dict[str, str]) -> dict:  # noqa: N803
        item = _STORE.get(Key["short_id"])
        return {"Item": dict(item)} if item else {}


class _InMemoryDynamoResource:
    def Table(self, name: str) -> _InMemoryTable:  # noqa: N802
        return _InMemoryTable(name)


boto3_stub = types.ModuleType("boto3")
boto3_stub.resource = lambda service_name, **kwargs: _InMemoryDynamoResource()
sys.modules["boto3"] = boto3_stub
sys.path.insert(0, str(BASE_DIR))

import create_url  # noqa: E402
import redirect_url  # noqa: E402


class LocalUrlShortenerHandler(BaseHTTPRequestHandler):
    def _send_cors_headers(self) -> None:
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")

    def _send_file(self, filename: str, status_code: int = 200) -> None:
        file_path = BASE_DIR / filename
        content = file_path.read_bytes()
        self.send_response(status_code)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def _send_lambda_response(self, resp: dict, is_localhost_shorten: bool = False) -> None:
        status = int(resp.get("statusCode", 200))
        headers = dict(resp.get("headers") or {})
        body = resp.get("body", "")

        if is_localhost_shorten and status == 200 and body:
            try:
                parsed = json.loads(body)
                if isinstance(parsed, dict) and str(parsed.get("short_url", "")).startswith("https://"):
                    host = self.headers.get("Host") or f"localhost:{PORT}"
                    if host.startswith("localhost") or host.startswith("127.0.0.1"):
                        parsed["short_url"] = parsed["short_url"].replace("https://", "http://", 1)
                        body = json.dumps(parsed)
            except json.JSONDecodeError:
                pass

        self.send_response(status)
        for k, v in headers.items():
            self.send_header(k, v)
        if "Access-Control-Allow-Origin" not in headers:
            self._send_cors_headers()
        self.end_headers()
        if body:
            self.wfile.write(body.encode("utf-8"))

    def do_OPTIONS(self) -> None:  # noqa: N802
        self.send_response(204)
        self._send_cors_headers()
        self.end_headers()

    def do_POST(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        if parsed.path != "/shorten":
            self.send_response(404)
            self._send_cors_headers()
            self.end_headers()
            self.wfile.write(json.dumps({"error": "Not found"}).encode("utf-8"))
            return

        length = int(self.headers.get("Content-Length", "0") or 0)
        raw_body = self.rfile.read(length).decode("utf-8") if length > 0 else "{}"
        event = {
            "body": raw_body,
            "headers": {"Host": self.headers.get("Host") or f"localhost:{PORT}"},
            "requestContext": {"stage": "local"},
        }
        resp = create_url.lambda_handler(event, None)
        self._send_lambda_response(resp, is_localhost_shorten=True)

    def do_GET(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        path = parsed.path

        if path in {"/", "/index.html"}:
            self._send_file("index.html", 200)
            return

        if path == "/error.html":
            self._send_file("error.html", 200)
            return

        if path == "/favicon.ico":
            self.send_response(204)
            self.end_headers()
            return

        if path == "/stats":
            payload = json.dumps({"total_urls": len(_STORE)}).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self._send_cors_headers()
            self.end_headers()
            self.wfile.write(payload)
            return

        short_id = path.lstrip("/").split("/")[0]
        resp = redirect_url.lambda_handler({"pathParameters": {"short_id": short_id}}, None)
        if resp.get("statusCode") == 404:
            self._send_file("error.html", 404)
            return
        self._send_lambda_response(resp)


def main() -> None:
    server = ThreadingHTTPServer(("127.0.0.1", PORT), LocalUrlShortenerHandler)
    print(f"URL Shortener running at http://localhost:{PORT}", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
