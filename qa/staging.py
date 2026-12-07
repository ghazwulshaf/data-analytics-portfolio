from __future__ import annotations

import json
import os
import secrets
import shutil
import socket
import ssl
import subprocess
import sys
import threading
import time
import urllib.request
from datetime import datetime, timedelta, timezone
from ipaddress import ip_address
from pathlib import Path

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID
from sqlalchemy import create_engine, text
from sqlalchemy.schema import CreateSchema, DropSchema

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
STAGING_ROOT = ROOT / ".qa-staging"
STATE_FILE = STAGING_ROOT / "session.json"
HTTPS_PORT = 8443
HTTP_PORT = 8080
BACKEND_PORT = 8001

sys.path.insert(0, str(ROOT))
from backend.app.config import settings  # noqa: E402
from backend.app.database import engine as configured_engine  # noqa: E402

from staging_gateway import start_http_redirect, start_https_gateway  # noqa: E402


def _check_port(port: int) -> None:
    with socket.socket() as probe:
        if probe.connect_ex(("127.0.0.1", port)) == 0:
            raise RuntimeError(f"Port {port} sudah digunakan; staging tidak akan mengambil alih proses tersebut.")


def _build_frontend() -> None:
    npm = shutil.which("npm.cmd") or shutil.which("npm")
    if not npm:
        raise RuntimeError("npm tidak ditemukan. Pasang Node.js sesuai package.json.")
    environment = os.environ.copy()
    environment["VITE_API_URL"] = ""
    result = subprocess.run(
        [npm, "run", "build"], cwd=ROOT, env=environment,
        capture_output=True, text=True, check=False,
    )
    if result.returncode:
        raise RuntimeError(f"Build frontend staging gagal:\n{result.stdout[-2000:]}\n{result.stderr[-2000:]}")
    print("Frontend production build siap; API memakai same-origin HTTPS.", flush=True)


def _create_certificate(directory: Path) -> tuple[Path, Path]:
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    subject = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "localhost QA staging")])
    now = datetime.now(timezone.utc)
    certificate = (
        x509.CertificateBuilder()
        .subject_name(subject)
        .issuer_name(subject)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - timedelta(minutes=2))
        .not_valid_after(now + timedelta(days=30))
        .add_extension(
            x509.SubjectAlternativeName([
                x509.DNSName("localhost"),
                x509.IPAddress(ip_address("127.0.0.1")),
            ]),
            critical=False,
        )
        .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
        .sign(key, hashes.SHA256())
    )
    key_path = directory / "localhost-key.pem"
    cert_path = directory / "localhost-cert.pem"
    key_path.write_bytes(key.private_bytes(
        serialization.Encoding.PEM,
        serialization.PrivateFormat.PKCS8,
        serialization.NoEncryption(),
    ))
    cert_path.write_bytes(certificate.public_bytes(serialization.Encoding.PEM))
    return cert_path, key_path


def _drop_schema(schema: str) -> None:
    if not schema.startswith("qa_stage_") or not schema.replace("_", "").isalnum():
        raise RuntimeError("Refusing cleanup: schema name is not a generated QA staging schema.")
    if configured_engine.dialect.name != "postgresql":
        raise RuntimeError("QA staging cleanup requires the configured PostgreSQL server.")
    with configured_engine.begin() as connection:
        connection.execute(DropSchema(schema, cascade=True, if_exists=True))


def cleanup() -> None:
    if not STATE_FILE.is_file():
        print("Tidak ada QA staging schema yang tercatat untuk dibersihkan.")
        return
    state = json.loads(STATE_FILE.read_text(encoding="utf-8"))
    schema = str(state.get("schema", ""))
    workdir = Path(state.get("workdir", "")).resolve()
    if STAGING_ROOT.resolve() not in workdir.parents:
        raise RuntimeError("Refusing cleanup: work directory is outside .qa-staging.")
    _check_port(BACKEND_PORT)
    _drop_schema(schema)
    shutil.rmtree(workdir)
    STATE_FILE.unlink(missing_ok=True)
    print(f"QA staging dibersihkan; schema {schema} sudah dihapus.", flush=True)


def start() -> None:
    if configured_engine.dialect.name != "postgresql":
        raise RuntimeError("QA staging membutuhkan DATABASE_URL PostgreSQL pada backend/.env.")
    if STATE_FILE.exists():
        raise RuntimeError("Sesi QA staging lama tercatat. Hentikan sesi tersebut atau jalankan `python qa/staging.py cleanup`.")
    for port in (HTTPS_PORT, HTTP_PORT, BACKEND_PORT):
        _check_port(port)
    npm = shutil.which("npm.cmd") or shutil.which("npm")
    if not npm:
        raise RuntimeError("npm tidak ditemukan. Pasang Node.js sesuai package.json.")

    STAGING_ROOT.mkdir(parents=True, exist_ok=True)
    schema = f"qa_stage_{secrets.token_hex(8)}"
    workdir = (STAGING_ROOT / schema).resolve()
    workdir.mkdir(parents=True)
    database_dir = workdir / "database"
    uploads_dir = workdir / "uploads"
    credentials_path = workdir / "credentials.json"
    cert_path, key_path = _create_certificate(workdir)
    if configured_engine.url.password is None:
        shutil.rmtree(workdir)
        raise RuntimeError("DATABASE_URL untuk PostgreSQL QA belum memuat password role yang valid.")

    child_environment = os.environ.copy()
    scoped_url = configured_engine.url.update_query_dict({"options": f"-csearch_path={schema}"})
    child_environment.update({
        "DATABASE_URL": scoped_url.render_as_string(hide_password=False),
        "ENVIRONMENT": "production",
        "SECRET_KEY": secrets.token_urlsafe(64),
        "ADMIN_USERNAME": "qa-admin",
        "ADMIN_PASSWORD": f"Qa-{secrets.token_urlsafe(30)}-9!",
        "FRONTEND_ORIGINS": f"https://localhost:{HTTPS_PORT},https://127.0.0.1:{HTTPS_PORT}",
        "UPLOAD_DIR": str(uploads_dir),
        "DATABASE_STORAGE_DIR": str(database_dir),
        "POSTGRESQL_BIN_DIR": settings.postgresql_bin_dir,
        "MAX_UPLOAD_MB": str(settings.max_upload_mb),
    })
    credentials_path.write_text(json.dumps({
        "username": child_environment["ADMIN_USERNAME"],
        "password": child_environment["ADMIN_PASSWORD"],
        "base_url": f"https://localhost:{HTTPS_PORT}",
        "warning": "Synthetic QA credential. Local only; deleted when staging stops.",
    }, indent=2), encoding="utf-8")
    STATE_FILE.write_text(json.dumps({"schema": schema, "workdir": str(workdir)}, indent=2), encoding="utf-8")

    backend_process = None
    https_server = None
    http_server = None
    try:
        with configured_engine.begin() as connection:
            connection.execute(CreateSchema(schema))
        _build_frontend()
        backend_process = subprocess.Popen(
            [
                sys.executable, "-m", "uvicorn", "app.main:app",
                "--host", "127.0.0.1", "--port", str(BACKEND_PORT),
                "--proxy-headers", "--forwarded-allow-ips", "127.0.0.1", "--no-access-log",
            ],
            cwd=BACKEND,
            env=child_environment,
        )
        backend_ready = False
        for _ in range(90):
            if backend_process.poll() is not None:
                raise RuntimeError(f"Backend staging berhenti saat startup (exit {backend_process.returncode}).")
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{BACKEND_PORT}/api/health", timeout=1) as response:
                    backend_ready = response.status == 200
                    break
            except Exception:
                time.sleep(1)
        if not backend_ready:
            raise RuntimeError("Backend staging tidak siap setelah 90 detik.")

        https_server = start_https_gateway(ROOT / "dist", cert_path, key_path, HTTPS_PORT)
        http_server = start_http_redirect(HTTP_PORT)
        threading.Thread(target=https_server.serve_forever, name="qa-staging-https", daemon=True).start()
        threading.Thread(target=http_server.serve_forever, name="qa-staging-http-redirect", daemon=True).start()

        tls_context = ssl._create_unverified_context()
        with urllib.request.urlopen(f"https://localhost:{HTTPS_PORT}/api/health", context=tls_context, timeout=5) as response:
            if response.status != 200:
                raise RuntimeError("HTTPS staging gateway health check failed.")
        print(f"QA staging siap: https://localhost:{HTTPS_PORT}", flush=True)
        print(f"HTTP dialihkan ke HTTPS: http://localhost:{HTTP_PORT}", flush=True)
        print(f"Backend internal: http://127.0.0.1:{BACKEND_PORT}", flush=True)
        print(f"Schema PostgreSQL terisolasi: {schema}", flush=True)
        print(f"Kredensial sintetis: {credentials_path}", flush=True)
        print(f"Sertifikat TLS self-signed: {cert_path}", flush=True)
        print("Playwright: set QA_BASE_URL=https://localhost:8443 dan QA_CREDENTIALS_FILE ke file kredensial di atas.", flush=True)
        print("Tekan Ctrl+C untuk menghentikan layanan dan menghapus schema serta data QA.", flush=True)
        while backend_process.poll() is None:
            time.sleep(1)
        raise RuntimeError(f"Backend staging berhenti (exit {backend_process.returncode}).")
    except KeyboardInterrupt:
        print("Menghentikan QA staging...")
    finally:
        for server in (https_server, http_server):
            if server:
                server.shutdown()
                server.server_close()
        if backend_process and backend_process.poll() is None:
            backend_process.terminate()
            try:
                backend_process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                backend_process.kill()
                backend_process.wait(timeout=5)
        if STATE_FILE.exists():
            cleanup()


if __name__ == "__main__":
    command = sys.argv[1] if len(sys.argv) > 1 else "start"
    if command == "start":
        start()
    elif command == "cleanup":
        cleanup()
    else:
        raise SystemExit("Usage: python qa/staging.py [start|cleanup]")
