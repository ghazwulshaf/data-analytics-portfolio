from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parents[1]
PROJECT_ROOT = BASE_DIR.parent.resolve()

class Settings(BaseSettings):
    app_name: str = "Data Analyst Portfolio API"
    environment: str = "development"
    database_url: str = "postgresql+psycopg://dev:pass123@localhost:5432/portfolio"
    secret_key: str = "development-only-change-this-secret-key"
    access_token_expire_minutes: int = 60
    admin_username: str = "admin"
    admin_password: str = "ChangeMe-Now-123!"
    frontend_origins: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:5187,http://127.0.0.1:5187"
    upload_dir: str = "uploads"
    max_upload_mb: int = 8
    postgresql_bin_dir: str = ""
    database_storage_dir: str = "database"

    model_config = SettingsConfigDict(env_file=BASE_DIR / ".env", env_file_encoding="utf-8", extra="ignore")

    @property
    def origins(self) -> list[str]:
        return [origin.strip() for origin in self.frontend_origins.split(",") if origin.strip()]

    @property
    def uploads_path(self) -> Path:
        path = BASE_DIR / self.upload_dir
        path.mkdir(parents=True, exist_ok=True)
        return path

    @property
    def database_path(self) -> Path:
        path = (PROJECT_ROOT / self.database_storage_dir).resolve()
        if path == PROJECT_ROOT or PROJECT_ROOT not in path.parents:
            raise ValueError("DATABASE_STORAGE_DIR harus berada di dalam root project.")
        return path

    @property
    def database_backups_path(self) -> Path:
        return self.database_path / "backups"

settings = Settings()


def validate_production_configuration(config: Settings) -> None:
    if config.environment.lower() != "production":
        return
    if len(config.secret_key) < 32 or config.secret_key == "development-only-change-this-secret-key":
        raise RuntimeError("SECRET_KEY production wajib berupa secret acak minimal 32 karakter.")
    if len(config.admin_password) < 16 or config.admin_password == "ChangeMe-Now-123!":
        raise RuntimeError("ADMIN_PASSWORD production wajib diatur eksplisit dengan minimal 16 karakter.")
    if not config.admin_username or config.admin_username.strip().lower() == "admin":
        raise RuntimeError("ADMIN_USERNAME production wajib diatur eksplisit dan bukan nilai default.")
