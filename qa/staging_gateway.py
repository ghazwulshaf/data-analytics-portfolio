from __future__ import annotations

import http.client
import json
import mimetypes
import ssl
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit


SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
    "Content-Security-Policy": "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; font-src 'self' data:; connect-src 'self'; object-src 'none'; base-uri 'self'; frame-ancestors 'none'; form-action 'self'",
    "Strict-Transport-Security": "max-age=300",
}


class StagingHandler(BaseHTTPRequestHandler):
    frontend_root: Path
    backend_port = 8001

    def log_message(self, _format: str, *_args: object) -> None:
        return

    def _headers(self, extra: dict[str, str] | None = None) -> None:
        for name, value in SECURITY_HEADERS.items():
            self.send_header(name, value)
        for name, value in (extra or {}).items():
            if name.lower() not in {key.lower() for key in SECURITY_HEADERS}:
                self.send_header(name, value)

    def _send(self, status: int, body: bytes, content_type: str, extra: dict[str, str] | None = None) -> None:
        self.send_response(status)
        self._headers({"Content-Type": content_type, "Content-Length": str(len(body)), **(extra or {})})
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def _proxy(self) -> None:
        body = None
        length = int(self.headers.get("Content-Length", "0"))
        if length > 12 * 1024 * 1024:
            self._send(413, b'{"detail":"Request body is too large for QA staging."}', "application/json")
            return
        if length:
            body = self.rfile.read(length)
        headers = {
            key: value
            for key, value in self.headers.items()
            if key.lower() not in {"host", "connection", "content-length", "accept-encoding"}
        }
        headers.update({
            "Host": f"127.0.0.1:{self.backend_port}",
            "X-Forwarded-For": self.client_address[0],
            "X-Forwarded-Proto": "https",
            "X-Forwarded-Host": self.headers.get("Host", "localhost:8443"),
        })
        connection = http.client.HTTPConnection("127.0.0.1", self.backend_port, timeout=45)
        try:
            connection.request(self.command, self.path, body=body, headers=headers)
            response = connection.getresponse()
            payload = response.read()
            forwarded = {
                name.lower(): value
                for name, value in response.getheaders()
                if name.lower() not in {"connection", "transfer-encoding", "content-length", "server", "date"}
            }
            self._send(response.status, payload, forwarded.pop("content-type", "application/octet-stream"), forwarded)
        except (OSError, http.client.HTTPException, TimeoutError):
            self._send(502, b'{"detail":"QA staging backend is unavailable."}', "application/json")
        finally:
            connection.close()

    def _static(self) -> None:
        pathname = unquote(urlsplit(self.path).path)
        relative = pathname.lstrip("/") or "index.html"
        candidate = (self.frontend_root / relative).resolve()
        if self.frontend_root not in candidate.parents and candidate != self.frontend_root:
            self._send(404, b"Not found", "text/plain; charset=utf-8")
            return
        if not candidate.is_file():
            if Path(pathname).suffix:
                self._send(404, b"Not found", "text/plain; charset=utf-8")
                return
            candidate = self.frontend_root / "index.html"
        try:
            body = candidate.read_bytes()
        except OSError:
            self._send(404, b"Not found", "text/plain; charset=utf-8")
            return
        content_type = mimetypes.guess_type(candidate.name)[0] or "application/octet-stream"
        if content_type.startswith("text/") or content_type in {"application/javascript", "application/json", "image/svg+xml"}:
            content_type += "; charset=utf-8"
        cache = "no-cache" if candidate.name == "index.html" else "public, max-age=31536000, immutable"
        self._send(200, body, content_type, {"Cache-Control": cache})

    def _dispatch(self) -> None:
        if urlsplit(self.path).path.startswith(("/api", "/uploads")):
            self._proxy()
        elif self.command in {"GET", "HEAD"}:
            self._static()
        else:
            self._send(405, b"Method not allowed", "text/plain; charset=utf-8", {"Allow": "GET, HEAD"})

    do_GET = _dispatch
    do_HEAD = _dispatch
    do_POST = _dispatch
    do_PUT = _dispatch
    do_PATCH = _dispatch
    do_DELETE = _dispatch
    do_OPTIONS = _dispatch


def start_https_gateway(frontend_root: Path, cert_path: Path, key_path: Path, port: int = 8443) -> ThreadingHTTPServer:
    handler = type("ConfiguredStagingHandler", (StagingHandler,), {"frontend_root": frontend_root.resolve()})
    server = ThreadingHTTPServer(("127.0.0.1", port), handler)
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    context.load_cert_chain(certfile=cert_path, keyfile=key_path)
    server.socket = context.wrap_socket(server.socket, server_side=True)
    return server


class RedirectHandler(BaseHTTPRequestHandler):
    def log_message(self, _format: str, *_args: object) -> None:
        return

    def do_GET(self) -> None:
        self.send_response(308)
        self.send_header("Location", f"https://localhost:8443{self.path}")
        self.send_header("Content-Length", "0")
        self.end_headers()

    do_HEAD = do_GET


def start_http_redirect(port: int = 8080) -> ThreadingHTTPServer:
    return ThreadingHTTPServer(("127.0.0.1", port), RedirectHandler)
