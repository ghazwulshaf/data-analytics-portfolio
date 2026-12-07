import json
import re
import os
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4
import bleach
from io import BytesIO
from PIL import Image, ImageOps, ImageSequence, UnidentifiedImageError
from pydantic import ValidationError
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from fastapi.responses import FileResponse
from sqlalchemy import inspect
from sqlalchemy.orm import Session
from ..database import get_db, engine
from ..models import (
    PageTranslation, ProfileTranslation, ProjectTranslation, PortfolioTranslation,
    SiteProfile, Skill, Experience, Portfolio, PortfolioGalleryImage, PortfolioCategory,
    PortfolioSpecialization, Technology, Methodology, ProjectType, Project, ProjectGalleryImage,
    ProjectCategory, ProjectSpecialization, ProjectTechnology, ProjectSkill,
    ProjectMethodology, ProjectSection, ProjectContentBlock, ProjectResource,
    PageContent, SiteSetting, ContactMessage, AdminUser
)
from ..schemas import (
    ContentTranslationInput, ProfileTranslationContent, PageTranslationContent, ExperienceInput,
    ProjectTranslationContent, ProfileInput, SkillInput, SkillOutput,
    PortfolioInput, ProjectInput, PageInput, SettingInput,
    PortfolioCategoryInput, PortfolioCategoryOutput,
    PortfolioSpecializationInput, PortfolioSpecializationOutput,
    TechnologyInput, TechnologyOutput, CatalogMethodologyInput, MethodologyOutput,
    ProjectSectionInput, ProjectSectionOutput, ProjectContentBlockInput,
    ProjectContentBlockOutput, ProjectResourceInput, ProjectResourceOutput,
)
from ..security import get_current_admin
from ..security import verify_password
from ..schemas import DatabasePasswordInput, DatabaseUserPasswordChangeInput
from ..config import settings
from psycopg import connect, sql
from dotenv import set_key

router = APIRouter(prefix="/api/admin", tags=["Admin management"], dependencies=[Depends(get_current_admin)])

@router.get("/overview")
def overview(db: Session = Depends(get_db)):
    return {"portfolios":db.query(Portfolio).count(),"projects":db.query(Project).count(),"published_projects":db.query(Project).filter(Project.is_published.is_(True)).count(),"skills":db.query(Skill).count(),"messages":db.query(ContactMessage).count(),"unread_messages":db.query(ContactMessage).filter(ContactMessage.is_read.is_(False)).count()}


def verify_database_password(payload: DatabasePasswordInput, user: AdminUser):
    if not verify_password(payload.password, user.password_hash):
        raise HTTPException(401, "Password administrator tidak sesuai.")


def postgres_url(password: str | None = None):
    if engine.dialect.name != "postgresql":
        raise HTTPException(501, "Database aktif bukan PostgreSQL.")
    return engine.url.set(password=password)


def postgres_tool(name: str) -> str:
    executable = f"{name}.exe" if os.name == "nt" else name
    configured_dir = settings.postgresql_bin_dir.strip()
    if configured_dir:
        configured_tool = Path(configured_dir).expanduser() / executable
        if configured_tool.is_file():
            return str(configured_tool.resolve())
        raise HTTPException(503, f"POSTGRESQL_BIN_DIR tidak berisi {executable}.")

    tool = shutil.which(name)
    if tool:
        return tool

    if os.name == "nt":
        install_root = Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "PostgreSQL"
        if install_root.is_dir():
            version_dirs = sorted(
                (entry for entry in install_root.iterdir() if entry.is_dir() and re.fullmatch(r"\d+(?:\.\d+)*", entry.name)),
                key=lambda entry: tuple(int(part) for part in entry.name.split(".")),
                reverse=True,
            )
            for version_dir in version_dirs:
                candidate = version_dir / "bin" / executable
                if candidate.is_file():
                    return str(candidate.resolve())

    raise HTTPException(503, f"Perintah {name} tidak ditemukan. Atur POSTGRESQL_BIN_DIR atau pasang PostgreSQL client tools.")


def libpq_url(url, password: str | None = None):
    return url.set(drivername="postgresql", password=password).render_as_string(hide_password=False)


def postgres_env(url) -> dict:
    env = os.environ.copy()
    if url.password:
        env["PGPASSWORD"] = url.password
    return env


def postgres_tool_diagnostic(result: subprocess.CompletedProcess, tool_name: str) -> str:
    raw = result.stderr.decode("utf-8", errors="replace") if isinstance(result.stderr, bytes) else (result.stderr or "")
    detail = " ".join(line.strip() for line in raw.splitlines() if line.strip())
    detail = re.sub(r"(?i)postgres(?:ql)?://[^\s@]+@", "postgresql://[credentials-redacted]@", detail)
    return detail[:400] or f"{tool_name} keluar dengan kode {result.returncode} tanpa detail error."


@router.post("/database/backup")
def backup_database(payload: DatabasePasswordInput, user: AdminUser = Depends(get_current_admin)):
    verify_database_password(payload, user)
    url = postgres_url()
    tool = postgres_tool("pg_dump")
    try:
        backup_dir = settings.database_backups_path
        backup_dir.mkdir(parents=True, exist_ok=True)
    except OSError as error:
        raise HTTPException(503, "Direktori database/backups tidak dapat ditulis oleh backend.") from error
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    target = backup_dir / f"portfolio-{stamp}-{uuid4().hex[:8]}.dump"
    try:
        result = subprocess.run(
            [tool, "--format=custom", "--no-owner", "--no-privileges", "--dbname", libpq_url(url), "--file", str(target)],
            env=postgres_env(url), capture_output=True, timeout=300, check=False,
        )
        if result.returncode:
            raise HTTPException(502, f"pg_dump gagal: {postgres_tool_diagnostic(result, 'pg_dump')}")
        return FileResponse(target, media_type="application/octet-stream", filename=target.name)
    except subprocess.TimeoutExpired as error:
        target.unlink(missing_ok=True)
        raise HTTPException(504, "Backup PostgreSQL melewati batas waktu.") from error
    except Exception:
        target.unlink(missing_ok=True)
        raise


@router.get("/database/backups")
def list_database_backups():
    try:
        backup_dir = settings.database_backups_path.resolve()
        backup_dir.mkdir(parents=True, exist_ok=True)
        backups = []
        for path in backup_dir.iterdir():
            if not re.fullmatch(r"portfolio-\d{8}T\d{6}Z-[0-9a-f]{8}\.dump", path.name):
                continue
            resolved = path.resolve()
            if resolved.parent != backup_dir or not resolved.is_file():
                continue
            stat = resolved.stat()
            backups.append({
                "name": path.name,
                "size_bytes": stat.st_size,
                "created_at": datetime.fromtimestamp(stat.st_mtime, timezone.utc).isoformat(),
            })
        backups.sort(key=lambda item: item["created_at"], reverse=True)
        return {"backups": backups, "directory": "database/backups"}
    except OSError as error:
        raise HTTPException(503, "Daftar backup tidak dapat dibaca dari database/backups.") from error


@router.post("/database/clear")
def clear_database(payload: DatabasePasswordInput, db: Session = Depends(get_db), user: AdminUser = Depends(get_current_admin)):
    verify_database_password(payload, user)
    if engine.dialect.name != "postgresql":
        raise HTTPException(501, "Database aktif bukan PostgreSQL.")
    tables = [table for table in inspect(engine).get_table_names() if table != "admin_users"]
    try:
        with engine.begin() as connection:
            if tables:
                quoted = ", ".join(engine.dialect.identifier_preparer.quote(table) for table in tables)
                connection.exec_driver_sql(f"TRUNCATE TABLE {quoted} RESTART IDENTITY CASCADE")
    except Exception as error:
        detail = str(getattr(error, "orig", error)).splitlines()[0][:300]
        raise HTTPException(409, f"Hapus data gagal. PostgreSQL menolak perubahan; tidak ada data yang dihapus. Detail: {detail}") from error
    return {"message": "Data aplikasi berhasil dihapus. Akun administrator tetap tersedia."}


@router.post("/database/restore")
def restore_database(password: str = Form(..., min_length=1, max_length=200), backup_name: str = Form(..., min_length=1, max_length=100), db: Session = Depends(get_db), user: AdminUser = Depends(get_current_admin)):
    verify_database_password(DatabasePasswordInput(password=password), user)
    url = postgres_url()
    tool = postgres_tool("pg_restore")
    if not re.fullmatch(r"portfolio-\d{8}T\d{6}Z-[0-9a-f]{8}\.dump", backup_name):
        raise HTTPException(422, "Pilih nama backup dari daftar backup PostgreSQL yang tersedia.")
    backup_dir = settings.database_backups_path.resolve()
    target = (backup_dir / backup_name).resolve()
    if target.parent != backup_dir or not target.is_file():
        raise HTTPException(404, "File backup tidak ditemukan. Perbarui daftar backup lalu pilih file yang tersedia.")
    if target.stat().st_size > 1024 * 1024 * 1024:
        raise HTTPException(413, "Ukuran backup maksimal 1 GB.")
    with target.open("rb") as backup_file:
        signature = backup_file.read(5)
    if signature != b"PGDMP":
        raise HTTPException(415, "File yang dipilih bukan arsip backup PostgreSQL custom yang valid.")
    try:
        # Release the authentication query's transaction before pg_restore drops/recreates tables.
        db.close()
        result = subprocess.run(
            [tool, "--clean", "--if-exists", "--no-owner", "--no-privileges", "--single-transaction", "--dbname", libpq_url(url), str(target)],
            env=postgres_env(url), capture_output=True, timeout=600, check=False,
        )
        if result.returncode:
            raise HTTPException(422, f"pg_restore gagal dan transaksi dibatalkan: {postgres_tool_diagnostic(result, 'pg_restore')}")
    except subprocess.TimeoutExpired as error:
        raise HTTPException(504, "Restore PostgreSQL melewati batas waktu.") from error
    return {"message": f"Database PostgreSQL berhasil dipulihkan dari {backup_name}.", "backup_name": backup_name}


@router.post("/database/change-user-password")
def change_database_user_password(payload: DatabaseUserPasswordChangeInput, db: Session = Depends(get_db), user: AdminUser = Depends(get_current_admin)):
    if not verify_password(payload.admin_password, user.password_hash):
        raise HTTPException(401, "Password administrator tidak sesuai.")
    url = postgres_url()
    if payload.username != url.username:
        raise HTTPException(422, "Username harus sama dengan role database yang digunakan aplikasi.")
    if os.getenv("DATABASE_URL"):
        raise HTTPException(409, "DATABASE_URL diatur melalui environment server. Ubah kredensial deployment terlebih dahulu agar koneksi tidak terputus.")
    config_path = settings.model_config.get("env_file")
    config_path = Path(config_path) if config_path else Path(__file__).resolve().parents[2] / ".env"
    try:
        old_connection_url = libpq_url(url, password=payload.old_password)
        if "connect_timeout" not in url.query:
            old_connection_url += "&connect_timeout=8" if "?" in old_connection_url else "?connect_timeout=8"
        connection = connect(old_connection_url)
        try:
            with connection.cursor() as cursor:
                cursor.execute(sql.SQL("ALTER ROLE {} WITH PASSWORD {}").format(sql.Identifier(payload.username), sql.Literal(payload.new_password)))
            connection.commit()
            try:
                set_key(str(config_path), "DATABASE_URL", url.set(password=payload.new_password).render_as_string(hide_password=False), quote_mode="always")
                if os.name != "nt":
                    config_path.chmod(0o600)
            except OSError:
                set_key(str(config_path), "DATABASE_URL", url.render_as_string(hide_password=False), quote_mode="always")
                with connection.cursor() as cursor:
                    cursor.execute(sql.SQL("ALTER ROLE {} WITH PASSWORD {}").format(sql.Identifier(payload.username), sql.Literal(payload.old_password)))
                connection.commit()
                raise
        finally:
            connection.close()
    except OSError as error:
        raise HTTPException(500, "Kredensial DATABASE_URL tidak dapat diperbarui pada backend/.env.") from error
    except Exception as error:
        raise HTTPException(401, "Username atau password lama PostgreSQL tidak valid, atau role tidak dapat mengubah password.") from error
    return {"message": "Password role PostgreSQL berhasil diubah dan disimpan ke backend/.env. Restart backend agar koneksi baru memakai password tersebut."}

TRANSLATION_MODELS = {
    "profile": (ProfileTranslation, ProfileTranslationContent, "profile_id"),
    "page": (PageTranslation, PageTranslationContent, "page_id"),
    "project": (ProjectTranslation, ProjectTranslationContent, "project_id"),
    "portfolio": (PortfolioTranslation, ProjectTranslationContent, "portfolio_id"),
}
TRANSLATION_REQUIRED = {
    "profile": ("name", "intro", "about"),
    "page": ("title", "subtitle", "body"),
    "project": ("title", "summary"),
    "portfolio": ("title", "summary"),
}

def translation_entity_exists(db: Session, entity_type: str, entity_id: int) -> bool:
    models_by_type = {"profile": SiteProfile, "page": PageContent, "project": Project, "portfolio": Portfolio}
    if entity_type not in models_by_type:
        raise HTTPException(404, "Jenis konten terjemahan tidak ditemukan.")
    if entity_type == "profile":
        return db.query(SiteProfile).filter(SiteProfile.id == entity_id).first() is not None
    return db.get(models_by_type[entity_type], entity_id) is not None

def translation_status(content: dict, entity_type: str) -> dict:
    missing = [key for key in TRANSLATION_REQUIRED[entity_type] if not str(content.get(key, "")).strip()]
    return {"is_complete": not missing, "missing_fields": missing}

@router.get("/translations/{entity_type}/{entity_id}")
def get_translations(entity_type: str, entity_id: int, db: Session = Depends(get_db)):
    if entity_type not in TRANSLATION_MODELS or not translation_entity_exists(db, entity_type, entity_id):
        raise HTTPException(404, "Konten terjemahan tidak ditemukan.")
    row_model, _, owner_field = TRANSLATION_MODELS[entity_type]
    rows = db.query(row_model).filter(getattr(row_model, owner_field) == entity_id).all()
    by_language = {row.language_code: row.content for row in rows}
    return {
        "entity_type": entity_type,
        "entity_id": entity_id,
        "languages": {
            language: {
                "content": by_language.get(language, {}),
                **translation_status(by_language.get(language, {}), entity_type),
            }
            for language in ("id", "en")
        },
    }

@router.put("/translations/{entity_type}/{entity_id}/{language_code}")
def save_translation(
    entity_type: str,
    entity_id: int,
    language_code: str,
    payload: ContentTranslationInput,
    db: Session = Depends(get_db),
):
    if language_code not in ("id", "en"):
        raise HTTPException(422, "Bahasa harus id atau en.")
    if entity_type not in TRANSLATION_MODELS or not translation_entity_exists(db, entity_type, entity_id):
        raise HTTPException(404, "Konten terjemahan tidak ditemukan.")
    row_model, content_model, owner_field = TRANSLATION_MODELS[entity_type]
    unknown_fields = set(payload.content) - set(content_model.model_fields)
    if unknown_fields:
        raise HTTPException(422, f"Field terjemahan tidak didukung: {', '.join(sorted(unknown_fields))}")
    try:
        content = content_model.model_validate(payload.content).model_dump(mode="json")
    except ValidationError as error:
        raise HTTPException(422, "Isi terjemahan tidak valid.") from error
    row = db.query(row_model).filter(
        getattr(row_model, owner_field) == entity_id,
        row_model.language_code == language_code,
    ).first()
    if row is None:
        row = row_model(**{owner_field: entity_id}, language_code=language_code, content=content)
        db.add(row)
    else:
        row.content = content
    db.commit()
    db.refresh(row)
    return {"language_code": language_code, "content": row.content, **translation_status(row.content, entity_type)}

@router.get("/profile")
def get_profile(db: Session = Depends(get_db)):
    p=db.query(SiteProfile).first()
    return {"id":p.id, **{c:getattr(p,c) for c in ["name","role","location","email","intro","about","linkedin_url","github_url"]}}

@router.put("/profile")
def update_profile(payload: ProfileInput, db: Session = Depends(get_db)):
    p=db.query(SiteProfile).first()
    if not p: p=SiteProfile(id=1); db.add(p)
    for key,value in payload.model_dump().items(): setattr(p,key,str(value) if key=="email" else value)
    db.commit(); db.refresh(p)
    return {c:getattr(p,c) for c in payload.model_fields}

@router.delete("/profile")
def clear_profile_data(db: Session = Depends(get_db)):
    """Clear profile content while preserving the singleton record required by public pages."""
    p = db.query(SiteProfile).first()
    if not p:
        raise HTTPException(404, "Data profil tidak ditemukan.")
    for field in ("name", "role", "location", "email", "intro", "about", "linkedin_url", "github_url"):
        setattr(p, field, "")
    db.query(ProfileTranslation).filter(ProfileTranslation.profile_id == p.id).delete(synchronize_session=False)
    db.commit()
    return {"message": "Data profil berhasil dihapus."}

@router.get("/skills")
def list_skills(db: Session = Depends(get_db)):
    return db.query(Skill).order_by(Skill.sort_order,Skill.id).all()

@router.post("/skills", status_code=201)
def create_skill(payload: SkillInput, db: Session = Depends(get_db)):
    if db.query(Skill).filter(Skill.name==payload.name).first(): raise HTTPException(409,"Nama skill sudah digunakan.")
    item=Skill(**payload.model_dump()); db.add(item); db.commit(); db.refresh(item); return item

@router.put("/skills/{item_id}")
def update_skill(item_id:int,payload:SkillInput,db:Session=Depends(get_db)):
    item=db.get(Skill,item_id)
    if not item: raise HTTPException(404,"Skill tidak ditemukan.")
    for k,v in payload.model_dump().items(): setattr(item,k,v)
    db.commit(); db.refresh(item); return item

@router.delete("/skills/{item_id}",status_code=204)
def delete_skill(item_id:int,db:Session=Depends(get_db)):
    item=db.get(Skill,item_id)
    if not item: raise HTTPException(404,"Skill tidak ditemukan.")
    db.delete(item); db.commit()

@router.get("/experiences")
def list_experiences(db: Session = Depends(get_db)):
    return db.query(Experience).order_by(Experience.kind, Experience.sort_order, Experience.id).all()

@router.post("/experiences", status_code=201)
def create_experience(payload: ExperienceInput, db: Session = Depends(get_db)):
    item = Experience(**payload.model_dump())
    db.add(item); db.commit(); db.refresh(item)
    return item

@router.put("/experiences/{item_id}")
def update_experience(item_id: int, payload: ExperienceInput, db: Session = Depends(get_db)):
    item = db.get(Experience, item_id)
    if not item: raise HTTPException(404, "Pengalaman tidak ditemukan.")
    for key, value in payload.model_dump().items(): setattr(item, key, value)
    db.commit(); db.refresh(item)
    return item

@router.delete("/experiences/{item_id}", status_code=204)
def delete_experience(item_id: int, db: Session = Depends(get_db)):
    item = db.get(Experience, item_id)
    if not item: raise HTTPException(404, "Pengalaman tidak ditemukan.")
    db.delete(item); db.commit()


def category_to_dict(item):
    return {
        "id": item.id,
        "slug": item.slug,
        "name": item.name,
        "short_description": item.short_description,
        "full_description": item.full_description,
        "icon": item.icon,
        "cover_image": item.cover_image,
        "display_order": item.display_order,
        "featured": item.featured,
        "is_published": item.is_published,
        "seo_title": item.seo_title,
        "seo_description": item.seo_description,
        "created_at": item.created_at,
        "updated_at": item.updated_at,
    }


def specialization_to_dict(item):
    return {
        "id": item.id,
        "category_id": item.category_id,
        "name": item.name,
        "slug": item.slug,
        "short_description": item.short_description,
        "full_description": item.full_description,
        "icon": item.icon,
        "display_order": item.display_order,
        "is_published": item.is_published,
        "created_at": item.created_at,
        "updated_at": item.updated_at,
    }


def technology_to_dict(item):
    return {
        "id": item.id,
        "name": item.name,
        "slug": item.slug,
        "description": item.description,
        "icon": item.icon,
        "display_order": item.display_order,
        "is_published": item.is_published,
        "created_at": item.created_at,
        "updated_at": item.updated_at,
    }


def methodology_to_dict(item):
    return {
        "id": item.id,
        "name": item.name,
        "slug": item.slug,
        "description": item.description,
        "display_order": item.display_order,
        "is_published": item.is_published,
        "created_at": item.created_at,
        "updated_at": item.updated_at,
    }


def section_to_dict(item):
    return {
        "id": item.id,
        "project_id": item.project_id,
        "title": item.title,
        "slug": item.slug,
        "description": item.description,
        "section_type": item.section_type,
        "template_name": item.template_name,
        "display_order": item.display_order,
        "is_visible": item.is_visible,
        "is_published": item.is_published,
        "layout": item.layout,
        "created_at": item.created_at,
        "updated_at": item.updated_at,
        "blocks": [
            {
                "id": block.id,
                "section_id": block.section_id,
                "block_type": block.block_type,
                "title": block.title,
                "identifier": block.identifier,
                "content": block.content,
                "config_json": block.config_json,
                "display_order": block.display_order,
                "is_visible": block.is_visible,
                "created_at": block.created_at,
                "updated_at": block.updated_at,
            }
            for block in sorted(item.blocks, key=lambda b: (b.display_order, b.id))
        ],
    }


def resource_to_dict(item):
    return {
        "id": item.id,
        "project_id": item.project_id,
        "label": item.label,
        "url": item.url,
        "resource_type": item.resource_type,
        "description": item.description,
        "sort_order": item.sort_order,
        "is_published": item.is_published,
        "created_at": item.created_at,
        "updated_at": item.updated_at,
    }


@router.get("/portfolio-categories")
def list_portfolio_categories(db: Session = Depends(get_db)):
    items = db.query(PortfolioCategory).order_by(PortfolioCategory.display_order, PortfolioCategory.id).all()
    return [category_to_dict(item) for item in items]


@router.post("/portfolio-categories", status_code=201)
def create_portfolio_category(payload: PortfolioCategoryInput, db: Session = Depends(get_db)):
    if db.query(PortfolioCategory).filter(PortfolioCategory.slug == payload.slug).first():
        raise HTTPException(409, "Slug kategori sudah digunakan.")
    item = PortfolioCategory(**payload.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    return category_to_dict(item)


@router.put("/portfolio-categories/{item_id}")
def update_portfolio_category(item_id: int, payload: PortfolioCategoryInput, db: Session = Depends(get_db)):
    item = db.get(PortfolioCategory, item_id)
    if not item:
        raise HTTPException(404, "Kategori tidak ditemukan.")
    duplicate = db.query(PortfolioCategory).filter(PortfolioCategory.slug == payload.slug, PortfolioCategory.id != item_id).first()
    if duplicate:
        raise HTTPException(409, "Slug kategori sudah digunakan.")
    for key, value in payload.model_dump().items():
        setattr(item, key, value)
    db.commit(); db.refresh(item)
    return category_to_dict(item)


@router.delete("/portfolio-categories/{item_id}", status_code=204)
def delete_portfolio_category(item_id: int, db: Session = Depends(get_db)):
    item = db.get(PortfolioCategory, item_id)
    if not item:
        raise HTTPException(404, "Kategori tidak ditemukan.")
    if db.query(ProjectCategory).filter(ProjectCategory.category_id == item_id).first():
        raise HTTPException(409, "Kategori masih digunakan oleh proyek. Hapus atau pindahkan relasi proyek terlebih dahulu.")
    db.delete(item)
    db.commit()


@router.get("/portfolio-specializations")
def list_portfolio_specializations(category_id: int | None = None, db: Session = Depends(get_db)):
    query = db.query(PortfolioSpecialization)
    if category_id is not None:
        query = query.filter(PortfolioSpecialization.category_id == category_id)
    items = query.order_by(PortfolioSpecialization.display_order, PortfolioSpecialization.id).all()
    return [specialization_to_dict(item) for item in items]


@router.post("/portfolio-specializations", status_code=201)
def create_portfolio_specialization(payload: PortfolioSpecializationInput, db: Session = Depends(get_db)):
    if not db.get(PortfolioCategory, payload.category_id):
        raise HTTPException(404, "Kategori induk tidak ditemukan.")
    if db.query(PortfolioSpecialization).filter(PortfolioSpecialization.category_id == payload.category_id, PortfolioSpecialization.slug == payload.slug).first():
        raise HTTPException(409, "Slug spesialisasi sudah digunakan di kategori ini.")
    item = PortfolioSpecialization(**payload.model_dump())
    db.add(item)
    db.commit(); db.refresh(item)
    return specialization_to_dict(item)


@router.put("/portfolio-specializations/{item_id}")
def update_portfolio_specialization(item_id: int, payload: PortfolioSpecializationInput, db: Session = Depends(get_db)):
    item = db.get(PortfolioSpecialization, item_id)
    if not item:
        raise HTTPException(404, "Spesialisasi tidak ditemukan.")
    if not db.get(PortfolioCategory, payload.category_id):
        raise HTTPException(404, "Kategori induk tidak ditemukan.")
    duplicate = db.query(PortfolioSpecialization).filter(
        PortfolioSpecialization.category_id == payload.category_id,
        PortfolioSpecialization.slug == payload.slug,
        PortfolioSpecialization.id != item_id,
    ).first()
    if duplicate:
        raise HTTPException(409, "Slug spesialisasi sudah digunakan di kategori ini.")
    for key, value in payload.model_dump().items():
        setattr(item, key, value)
    db.commit(); db.refresh(item)
    return specialization_to_dict(item)


@router.delete("/portfolio-specializations/{item_id}", status_code=204)
def delete_portfolio_specialization(item_id: int, db: Session = Depends(get_db)):
    item = db.get(PortfolioSpecialization, item_id)
    if not item:
        raise HTTPException(404, "Spesialisasi tidak ditemukan.")
    if db.query(ProjectSpecialization).filter(ProjectSpecialization.specialization_id == item_id).first():
        raise HTTPException(409, "Spesialisasi masih digunakan oleh proyek. Hapus atau pindahkan relasi proyek terlebih dahulu.")
    db.delete(item)
    db.commit()


@router.get("/technologies")
def list_technologies(db: Session = Depends(get_db)):
    items = db.query(Technology).order_by(Technology.display_order, Technology.id).all()
    return [technology_to_dict(item) for item in items]


@router.post("/technologies", status_code=201)
def create_technology(payload: TechnologyInput, db: Session = Depends(get_db)):
    if db.query(Technology).filter((Technology.name == payload.name) | (Technology.slug == payload.slug)).first():
        raise HTTPException(409, "Nama atau slug teknologi sudah digunakan.")
    item = Technology(**payload.model_dump())
    db.add(item); db.commit(); db.refresh(item)
    return technology_to_dict(item)


@router.put("/technologies/{item_id}")
def update_technology(item_id: int, payload: TechnologyInput, db: Session = Depends(get_db)):
    item = db.get(Technology, item_id)
    if not item:
        raise HTTPException(404, "Teknologi tidak ditemukan.")
    duplicate = db.query(Technology).filter((Technology.name == payload.name) | (Technology.slug == payload.slug), Technology.id != item_id).first()
    if duplicate:
        raise HTTPException(409, "Nama atau slug teknologi sudah digunakan.")
    for key, value in payload.model_dump().items():
        setattr(item, key, value)
    db.commit(); db.refresh(item)
    return technology_to_dict(item)


@router.delete("/technologies/{item_id}", status_code=204)
def delete_technology(item_id: int, db: Session = Depends(get_db)):
    item = db.get(Technology, item_id)
    if not item:
        raise HTTPException(404, "Teknologi tidak ditemukan.")
    if db.query(ProjectTechnology).filter(ProjectTechnology.technology_id == item_id).first():
        raise HTTPException(409, "Teknologi masih digunakan oleh proyek. Hapus atau pindahkan relasi proyek terlebih dahulu.")
    db.delete(item); db.commit()


@router.get("/methodologies")
def list_methodologies(db: Session = Depends(get_db)):
    items = db.query(Methodology).order_by(Methodology.display_order, Methodology.id).all()
    return [methodology_to_dict(item) for item in items]


@router.post("/methodologies", status_code=201)
def create_methodology(payload: CatalogMethodologyInput, db: Session = Depends(get_db)):
    if db.query(Methodology).filter((Methodology.name == payload.name) | (Methodology.slug == payload.slug)).first():
        raise HTTPException(409, "Nama atau slug metodologi sudah digunakan.")
    item = Methodology(**payload.model_dump())
    db.add(item); db.commit(); db.refresh(item)
    return methodology_to_dict(item)


@router.put("/methodologies/{item_id}")
def update_methodology(item_id: int, payload: CatalogMethodologyInput, db: Session = Depends(get_db)):
    item = db.get(Methodology, item_id)
    if not item:
        raise HTTPException(404, "Metodologi tidak ditemukan.")
    duplicate = db.query(Methodology).filter((Methodology.name == payload.name) | (Methodology.slug == payload.slug), Methodology.id != item_id).first()
    if duplicate:
        raise HTTPException(409, "Nama atau slug metodologi sudah digunakan.")
    for key, value in payload.model_dump().items():
        setattr(item, key, value)
    db.commit(); db.refresh(item)
    return methodology_to_dict(item)


@router.delete("/methodologies/{item_id}", status_code=204)
def delete_methodology(item_id: int, db: Session = Depends(get_db)):
    item = db.get(Methodology, item_id)
    if not item:
        raise HTTPException(404, "Metodologi tidak ditemukan.")
    if db.query(ProjectMethodology).filter(ProjectMethodology.methodology_id == item_id).first():
        raise HTTPException(409, "Metodologi masih digunakan oleh proyek. Hapus atau pindahkan relasi proyek terlebih dahulu.")
    db.delete(item); db.commit()


def portfolio_to_dict(item):
    return {"id":item.id,"slug":item.slug,"title":item.title,"category":item.category,"year":item.year,"project_type":item.project_type,"summary":item.summary,"detail_html":item.detail_html,"problem":item.problem,"approach":json.loads(item.approach_json or "[]"),"outcome":item.outcome,"gallery_images":[{"image_url":image.image_url,"alt_text":image.alt_text,"sort_order":image.sort_order} for image in item.gallery_images],"tools":json.loads(item.tools_json or "[]"),"metric":item.metric,"tone":item.tone,"cover_image":item.cover_image,"featured":item.featured,"is_published":item.is_published,"sort_order":item.sort_order}

def apply_portfolio(item,payload):
    data=payload.model_dump()
    data["approach_json"]=json.dumps(data.pop("approach"),ensure_ascii=False)
    data["tools_json"]=json.dumps(data.pop("tools"),ensure_ascii=False)
    gallery_images=data.pop("gallery_images")
    data["detail_html"]=bleach.clean(data["detail_html"],tags={"a","b","blockquote","br","div","em","h2","h3","h4","hr","i","li","ol","p","strong","u","ul"},attributes={"a":["href","title"]},protocols={"http","https","mailto"},strip=True)
    item.gallery_images.clear()
    for key,value in data.items(): setattr(item,key,value)
    item.gallery_images.extend(PortfolioGalleryImage(**image) for image in gallery_images)

@router.get("/portfolio")
def list_portfolios(db:Session=Depends(get_db)):
    items=db.query(Portfolio).order_by(Portfolio.sort_order,Portfolio.id).all()
    return [portfolio_to_dict(item) for item in items]

@router.post("/portfolio",status_code=201)
def create_portfolio(payload:PortfolioInput,db:Session=Depends(get_db)):
    if db.query(Portfolio).filter(Portfolio.slug==payload.slug).first(): raise HTTPException(409,"Slug portfolio sudah digunakan.")
    item=Portfolio(); apply_portfolio(item,payload); db.add(item); db.commit(); db.refresh(item); return portfolio_to_dict(item)

@router.put("/portfolio/{item_id}")
def update_portfolio(item_id:int,payload:PortfolioInput,db:Session=Depends(get_db)):
    item=db.get(Portfolio,item_id)
    if not item: raise HTTPException(404,"Portfolio tidak ditemukan.")
    duplicate=db.query(Portfolio).filter(Portfolio.slug==payload.slug,Portfolio.id!=item_id).first()
    if duplicate: raise HTTPException(409,"Slug portfolio sudah digunakan.")
    apply_portfolio(item,payload); db.commit(); db.refresh(item); return portfolio_to_dict(item)

@router.delete("/portfolio/{item_id}",status_code=204)
def delete_portfolio(item_id:int,db:Session=Depends(get_db)):
    item=db.get(Portfolio,item_id)
    if not item: raise HTTPException(404,"Portfolio tidak ditemukan.")
    db.query(Project).filter(Project.portfolio_id==item_id).update({Project.portfolio_id:None})
    db.delete(item); db.commit()

@router.get("/projects")
def list_projects(db:Session=Depends(get_db)):
    items=db.query(Project).order_by(Project.sort_order,Project.id).all()
    return [project_to_dict(p) for p in items]

def project_to_dict(p):
    return {"id":p.id,"slug":p.slug,"title":p.title,"category":p.category,"year":p.year,"project_type":p.project_type,"summary":p.summary,"detail_html":p.detail_html,"portfolio_id":p.portfolio_id,"gallery_images":[{"image_url":image.image_url,"alt_text":image.alt_text,"sort_order":image.sort_order} for image in p.gallery_images],"problem":p.problem,"approach":json.loads(p.approach_json or "[]"),"outcome":p.outcome,"tools":json.loads(p.tools_json or "[]"),"metric":p.metric,"tone":p.tone,"cover_image":p.cover_image,"featured":p.featured,"is_published":p.is_published,"sort_order":p.sort_order,"industry":p.industry,"start_date":p.start_date,"completion_date":p.completion_date,"duration":p.duration,"publication_date":p.publication_date,"seo_title":p.seo_title,"seo_description":p.seo_description,"business_background":p.business_background,"dataset_info":p.dataset_info or {},"data_preparation":p.data_preparation or {},"exploratory_analysis":p.exploratory_analysis or {},"methodology":p.methodology or {},"objectives":p.objectives or [],"research_questions":p.research_questions or [],"expected_outcomes":p.expected_outcomes or [],"findings":p.findings or [],"recommendations":p.recommendations or [],"outcomes":p.outcomes or {},"visualizations":p.visualizations or [],"references":p.references or []}

def apply_project(item,payload):
    data=payload.model_dump()
    for key in ("dataset_info","data_preparation","exploratory_analysis","methodology","outcomes"):
        value=getattr(payload,key)
        data[key]=value.model_dump() if value is not None else None
    for key in ("findings","recommendations","visualizations","references"):
        data[key]=[entry.model_dump() for entry in getattr(payload,key)]
    data["approach_json"]=json.dumps(data.pop("approach"),ensure_ascii=False)
    data["tools_json"]=json.dumps(data.pop("tools"),ensure_ascii=False)
    gallery_images=data.pop("gallery_images")
    data["detail_html"]=bleach.clean(data["detail_html"],tags={"a","b","blockquote","br","div","em","h2","h3","h4","hr","i","li","ol","p","strong","u","ul"},attributes={"a":["href","title"]},protocols={"http","https","mailto"},strip=True)
    item.gallery_images.clear()
    for k,v in data.items(): setattr(item,k,v)
    item.gallery_images.extend(ProjectGalleryImage(**image) for image in gallery_images)

@router.post("/projects",status_code=201)
def create_project(payload:ProjectInput,db:Session=Depends(get_db)):
    if db.query(Project).filter(Project.slug==payload.slug).first(): raise HTTPException(409,"Slug proyek sudah digunakan.")
    if payload.portfolio_id is not None and not db.get(Portfolio,payload.portfolio_id): raise HTTPException(404,"Portfolio yang dipilih tidak ditemukan.")
    item=Project(); apply_project(item,payload); db.add(item); db.commit(); db.refresh(item); return project_to_dict(item)

@router.put("/projects/{item_id}")
def update_project(item_id:int,payload:ProjectInput,db:Session=Depends(get_db)):
    item=db.get(Project,item_id)
    if not item: raise HTTPException(404,"Proyek tidak ditemukan.")
    duplicate=db.query(Project).filter(Project.slug==payload.slug,Project.id!=item_id).first()
    if duplicate: raise HTTPException(409,"Slug proyek sudah digunakan.")
    if payload.portfolio_id is not None and not db.get(Portfolio,payload.portfolio_id): raise HTTPException(404,"Portfolio yang dipilih tidak ditemukan.")
    apply_project(item,payload); db.commit(); db.refresh(item); return project_to_dict(item)

@router.delete("/projects/{item_id}",status_code=204)
def delete_project(item_id:int,db:Session=Depends(get_db)):
    item=db.get(Project,item_id)
    if not item: raise HTTPException(404,"Proyek tidak ditemukan.")
    db.delete(item); db.commit()


@router.get("/projects/{project_id}/categories")
def list_project_categories(project_id: int, db: Session = Depends(get_db)):
    project = db.get(Project, project_id)
    if not project:
        raise HTTPException(404, "Proyek tidak ditemukan.")
    return {"project_id": project_id, "category_ids": [link.category_id for link in project.category_links]}


@router.post("/projects/{project_id}/categories")
def assign_project_categories(project_id: int, payload: dict, db: Session = Depends(get_db)):
    project = db.get(Project, project_id)
    if not project:
        raise HTTPException(404, "Proyek tidak ditemukan.")
    db.query(ProjectCategory).filter(ProjectCategory.project_id == project_id).delete()
    for category_id in payload.get("category_ids", []):
        if not db.get(PortfolioCategory, category_id):
            raise HTTPException(404, f"Kategori {category_id} tidak ditemukan.")
        db.add(ProjectCategory(project_id=project_id, category_id=category_id))
    db.commit()
    return {"project_id": project_id, "category_ids": [link.category_id for link in project.category_links]}


@router.get("/projects/{project_id}/specializations")
def list_project_specializations(project_id: int, db: Session = Depends(get_db)):
    project = db.get(Project, project_id)
    if not project:
        raise HTTPException(404, "Proyek tidak ditemukan.")
    return {"project_id": project_id, "specialization_ids": [link.specialization_id for link in project.specialization_links]}


@router.post("/projects/{project_id}/specializations")
def assign_project_specializations(project_id: int, payload: dict, db: Session = Depends(get_db)):
    project = db.get(Project, project_id)
    if not project:
        raise HTTPException(404, "Proyek tidak ditemukan.")
    db.query(ProjectSpecialization).filter(ProjectSpecialization.project_id == project_id).delete()
    for specialization_id in payload.get("specialization_ids", []):
        spec = db.get(PortfolioSpecialization, specialization_id)
        if not spec:
            raise HTTPException(404, f"Spesialisasi {specialization_id} tidak ditemukan.")
        db.add(ProjectSpecialization(project_id=project_id, specialization_id=specialization_id))
    db.commit()
    return {"project_id": project_id, "specialization_ids": [link.specialization_id for link in project.specialization_links]}


@router.get("/projects/{project_id}/technologies")
def list_project_technologies(project_id: int, db: Session = Depends(get_db)):
    project = db.get(Project, project_id)
    if not project:
        raise HTTPException(404, "Proyek tidak ditemukan.")
    return {"project_id": project_id, "technology_ids": [link.technology_id for link in project.technology_links]}


@router.post("/projects/{project_id}/technologies")
def assign_project_technologies(project_id: int, payload: dict, db: Session = Depends(get_db)):
    project = db.get(Project, project_id)
    if not project:
        raise HTTPException(404, "Proyek tidak ditemukan.")
    db.query(ProjectTechnology).filter(ProjectTechnology.project_id == project_id).delete()
    for technology_id in payload.get("technology_ids", []):
        if not db.get(Technology, technology_id):
            raise HTTPException(404, f"Teknologi {technology_id} tidak ditemukan.")
        db.add(ProjectTechnology(project_id=project_id, technology_id=technology_id))
    db.commit()
    return {"project_id": project_id, "technology_ids": [link.technology_id for link in project.technology_links]}


@router.get("/projects/{project_id}/skills")
def list_project_skills(project_id: int, db: Session = Depends(get_db)):
    project = db.get(Project, project_id)
    if not project:
        raise HTTPException(404, "Proyek tidak ditemukan.")
    return {"project_id": project_id, "skill_ids": [link.skill_id for link in project.skill_links]}


@router.post("/projects/{project_id}/skills")
def assign_project_skills(project_id: int, payload: dict, db: Session = Depends(get_db)):
    project = db.get(Project, project_id)
    if not project:
        raise HTTPException(404, "Proyek tidak ditemukan.")
    db.query(ProjectSkill).filter(ProjectSkill.project_id == project_id).delete()
    for skill_id in payload.get("skill_ids", []):
        if not db.get(Skill, skill_id):
            raise HTTPException(404, f"Skill {skill_id} tidak ditemukan.")
        db.add(ProjectSkill(project_id=project_id, skill_id=skill_id))
    db.commit()
    return {"project_id": project_id, "skill_ids": [link.skill_id for link in project.skill_links]}


@router.get("/projects/{project_id}/methodologies")
def list_project_methodologies(project_id: int, db: Session = Depends(get_db)):
    project = db.get(Project, project_id)
    if not project:
        raise HTTPException(404, "Proyek tidak ditemukan.")
    return {"project_id": project_id, "methodology_ids": [link.methodology_id for link in project.methodology_links]}


@router.post("/projects/{project_id}/methodologies")
def assign_project_methodologies(project_id: int, payload: dict, db: Session = Depends(get_db)):
    project = db.get(Project, project_id)
    if not project:
        raise HTTPException(404, "Proyek tidak ditemukan.")
    db.query(ProjectMethodology).filter(ProjectMethodology.project_id == project_id).delete()
    for methodology_id in payload.get("methodology_ids", []):
        if not db.get(Methodology, methodology_id):
            raise HTTPException(404, f"Metodologi {methodology_id} tidak ditemukan.")
        db.add(ProjectMethodology(project_id=project_id, methodology_id=methodology_id))
    db.commit()
    return {"project_id": project_id, "methodology_ids": [link.methodology_id for link in project.methodology_links]}


@router.get("/projects/{project_id}/sections")
def list_project_sections(project_id: int, db: Session = Depends(get_db)):
    project = db.get(Project, project_id)
    if not project:
        raise HTTPException(404, "Proyek tidak ditemukan.")
    sections = db.query(ProjectSection).filter(ProjectSection.project_id == project_id).order_by(ProjectSection.display_order, ProjectSection.id).all()
    return [section_to_dict(section) for section in sections]


@router.post("/projects/{project_id}/sections", status_code=201)
def create_project_section(project_id: int, payload: ProjectSectionInput, db: Session = Depends(get_db)):
    project = db.get(Project, project_id)
    if not project:
        raise HTTPException(404, "Proyek tidak ditemukan.")
    item = ProjectSection(project_id=project_id, **payload.model_dump())
    db.add(item); db.commit(); db.refresh(item)
    return section_to_dict(item)


@router.put("/project-sections/{section_id}")
def update_project_section(section_id: int, payload: ProjectSectionInput, db: Session = Depends(get_db)):
    item = db.get(ProjectSection, section_id)
    if not item: raise HTTPException(404, "Section tidak ditemukan.")
    for key, value in payload.model_dump().items():
        setattr(item, key, value)
    db.commit(); db.refresh(item)
    return section_to_dict(item)


@router.delete("/project-sections/{section_id}", status_code=204)
def delete_project_section(section_id: int, db: Session = Depends(get_db)):
    item = db.get(ProjectSection, section_id)
    if not item: raise HTTPException(404, "Section tidak ditemukan.")
    db.delete(item); db.commit()


@router.get("/project-sections/{section_id}/blocks")
def list_project_section_blocks(section_id: int, db: Session = Depends(get_db)):
    section = db.get(ProjectSection, section_id)
    if not section: raise HTTPException(404, "Section tidak ditemukan.")
    blocks = db.query(ProjectContentBlock).filter(ProjectContentBlock.section_id == section_id).order_by(ProjectContentBlock.display_order, ProjectContentBlock.id).all()
    return [
        {
            "id": block.id,
            "section_id": block.section_id,
            "block_type": block.block_type,
            "title": block.title,
            "identifier": block.identifier,
            "content": block.content,
            "config_json": block.config_json,
            "display_order": block.display_order,
            "is_visible": block.is_visible,
            "created_at": block.created_at,
            "updated_at": block.updated_at,
        }
        for block in blocks
    ]


@router.post("/project-sections/{section_id}/blocks", status_code=201)
def create_project_content_block(section_id: int, payload: ProjectContentBlockInput, db: Session = Depends(get_db)):
    section = db.get(ProjectSection, section_id)
    if not section: raise HTTPException(404, "Section tidak ditemukan.")
    item = ProjectContentBlock(section_id=section_id, **payload.model_dump())
    db.add(item); db.commit(); db.refresh(item)
    return {
        "id": item.id,
        "section_id": item.section_id,
        "block_type": item.block_type,
        "title": item.title,
        "identifier": item.identifier,
        "content": item.content,
        "config_json": item.config_json,
        "display_order": item.display_order,
        "is_visible": item.is_visible,
        "created_at": item.created_at,
        "updated_at": item.updated_at,
    }


@router.put("/project-content-blocks/{block_id}")
def update_project_content_block(block_id: int, payload: ProjectContentBlockInput, db: Session = Depends(get_db)):
    item = db.get(ProjectContentBlock, block_id)
    if not item: raise HTTPException(404, "Konten blok tidak ditemukan.")
    for key, value in payload.model_dump().items():
        setattr(item, key, value)
    db.commit(); db.refresh(item)
    return {
        "id": item.id,
        "section_id": item.section_id,
        "block_type": item.block_type,
        "title": item.title,
        "identifier": item.identifier,
        "content": item.content,
        "config_json": item.config_json,
        "display_order": item.display_order,
        "is_visible": item.is_visible,
        "created_at": item.created_at,
        "updated_at": item.updated_at,
    }


@router.delete("/project-content-blocks/{block_id}", status_code=204)
def delete_project_content_block(block_id: int, db: Session = Depends(get_db)):
    item = db.get(ProjectContentBlock, block_id)
    if not item: raise HTTPException(404, "Konten blok tidak ditemukan.")
    db.delete(item); db.commit()


@router.get("/projects/{project_id}/resources")
def list_project_resources(project_id: int, db: Session = Depends(get_db)):
    project = db.get(Project, project_id)
    if not project: raise HTTPException(404, "Proyek tidak ditemukan.")
    items = db.query(ProjectResource).filter(ProjectResource.project_id == project_id).order_by(ProjectResource.sort_order, ProjectResource.id).all()
    return [resource_to_dict(item) for item in items]


@router.post("/projects/{project_id}/resources", status_code=201)
def create_project_resource(project_id: int, payload: ProjectResourceInput, db: Session = Depends(get_db)):
    project = db.get(Project, project_id)
    if not project: raise HTTPException(404, "Proyek tidak ditemukan.")
    item = ProjectResource(project_id=project_id, **payload.model_dump())
    db.add(item); db.commit(); db.refresh(item)
    return resource_to_dict(item)


@router.put("/project-resources/{resource_id}")
def update_project_resource(resource_id: int, payload: ProjectResourceInput, db: Session = Depends(get_db)):
    item = db.get(ProjectResource, resource_id)
    if not item: raise HTTPException(404, "Resource tidak ditemukan.")
    for key, value in payload.model_dump().items():
        setattr(item, key, value)
    db.commit(); db.refresh(item)
    return resource_to_dict(item)


@router.delete("/project-resources/{resource_id}", status_code=204)
def delete_project_resource(resource_id: int, db: Session = Depends(get_db)):
    item = db.get(ProjectResource, resource_id)
    if not item: raise HTTPException(404, "Resource tidak ditemukan.")
    db.delete(item); db.commit()


@router.get("/pages")
def list_pages(db:Session=Depends(get_db)):
    return db.query(PageContent).order_by(PageContent.id).all()

@router.put("/pages/{slug}")
def update_page(slug:str,payload:PageInput,db:Session=Depends(get_db)):
    if slug!=payload.slug: raise HTTPException(400,"Slug URL dan isi tidak sama.")
    item=db.query(PageContent).filter(PageContent.slug==slug).first()
    if not item: item=PageContent(slug=slug); db.add(item)
    for k,v in payload.model_dump().items(): setattr(item,k,v)
    db.commit(); db.refresh(item); return item

@router.delete("/pages/{slug}")
def clear_page_data(slug: str, db: Session = Depends(get_db)):
    allowed_slugs = {"home", "about", "portfolio", "projects", "contact"}
    if slug not in allowed_slugs:
        raise HTTPException(400, "Slug halaman tidak valid.")
    item = db.query(PageContent).filter(PageContent.slug == slug).first()
    if not item:
        raise HTTPException(404, "Data halaman tidak ditemukan.")
    item.title = ""
    item.subtitle = ""
    item.body = ""
    item.is_visible = False
    db.query(PageTranslation).filter(PageTranslation.page_id == item.id).delete(synchronize_session=False)
    db.commit()
    return {"message": "Data konten halaman berhasil dihapus."}

@router.get("/settings")
def list_settings(db:Session=Depends(get_db)):
    return db.query(SiteSetting).order_by(SiteSetting.key).all()

@router.put("/settings")
def update_setting(payload:SettingInput,db:Session=Depends(get_db)):
    item=db.query(SiteSetting).filter(SiteSetting.key==payload.key).first()
    if not item: item=SiteSetting(key=payload.key); db.add(item)
    item.value=payload.value; db.commit(); db.refresh(item); return item

@router.get("/messages")
def list_messages(db:Session=Depends(get_db)):
    return db.query(ContactMessage).order_by(ContactMessage.created_at.desc()).all()

@router.patch("/messages/{item_id}/read")
def mark_message_read(item_id:int,db:Session=Depends(get_db)):
    item=db.get(ContactMessage,item_id)
    if not item: raise HTTPException(404,"Pesan tidak ditemukan.")
    item.is_read=True; db.commit(); return {"success":True}

@router.delete("/messages/{item_id}",status_code=204)
def delete_message(item_id:int,db:Session=Depends(get_db)):
    item=db.get(ContactMessage,item_id)
    if not item: raise HTTPException(404,"Pesan tidak ditemukan.")
    db.delete(item); db.commit()

ALLOWED_TYPES={"image/jpeg":".jpg","image/png":".png","image/webp":".webp","image/gif":".gif"}
MAX_IMAGE_PIXELS = 25_000_000
PIL_FORMATS = {"image/jpeg": "JPEG", "image/png": "PNG", "image/webp": "WEBP", "image/gif": "GIF"}
@router.post("/upload")
async def upload_image(file:UploadFile=File(...)):
    if file.content_type not in ALLOWED_TYPES: raise HTTPException(415,"Format file harus JPG, PNG, WEBP, atau GIF.")
    content=await file.read(settings.max_upload_mb*1024*1024+1)
    if len(content)>settings.max_upload_mb*1024*1024: raise HTTPException(413,f"Ukuran file maksimal {settings.max_upload_mb} MB.")
    try:
        with Image.open(BytesIO(content)) as image:
            if image.format != PIL_FORMATS[file.content_type]:
                raise HTTPException(415, "Isi file tidak cocok dengan tipe gambar yang dikirim.")
            if image.width * image.height > MAX_IMAGE_PIXELS:
                raise HTTPException(413, "Dimensi gambar melebihi batas aman 25 megapiksel.")
            image_format = image.format
            image.verify()
        with Image.open(BytesIO(content)) as image:
            image.load()
            output = BytesIO()
            if image_format == "GIF" and getattr(image, "is_animated", False):
                animation_info = image.info.copy()
                frames = [frame.copy() for frame in ImageSequence.Iterator(image)]
                for frame in frames:
                    if frame.width * frame.height > MAX_IMAGE_PIXELS:
                        raise HTTPException(413, "Dimensi gambar melebihi batas aman 25 megapiksel.")
                frames[0].save(
                    output,
                    format="GIF",
                    save_all=True,
                    append_images=frames[1:],
                    duration=[frame.info.get("duration", animation_info.get("duration", 100)) for frame in frames],
                    loop=animation_info.get("loop", 0),
                    optimize=True,
                )
            else:
                image = ImageOps.exif_transpose(image)
                if file.content_type == "image/jpeg" and image.mode not in ("RGB", "L"):
                    image = image.convert("RGB")
                image.save(output, format=PIL_FORMATS[file.content_type], optimize=True)
            content = output.getvalue()
            if len(content) > settings.max_upload_mb * 1024 * 1024:
                raise HTTPException(413, f"Ukuran file setelah pemrosesan melebihi batas {settings.max_upload_mb} MB.")
    except HTTPException:
        raise
    except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError) as error:
        raise HTTPException(415, "File gambar rusak atau tidak dapat didekode sepenuhnya.") from error
    suffix=ALLOWED_TYPES[file.content_type]
    name=f"{uuid4().hex}{suffix}"
    target=settings.uploads_path/name
    target.write_bytes(content)
    return {"filename":name,"url":f"/uploads/{name}","size":len(content)}
