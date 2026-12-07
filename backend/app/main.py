from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy import MetaData, Table, inspect, text
from .config import settings, validate_production_configuration
from .database import Base, engine, SessionLocal
from . import models
from .migrations import upgrade_additive_schema, backfill_indonesian_translations
from .seed import seed_database
from .routers import auth, public, admin

def migrate_legacy_work():
    inspector = inspect(engine)
    project_columns = {column["name"] for column in inspector.get_columns("projects")}
    if "detail_html" not in project_columns:
        with engine.begin() as connection:
            connection.execute(text("ALTER TABLE projects ADD COLUMN detail_html TEXT NOT NULL DEFAULT ''"))
    if "portfolio_id" not in project_columns:
        with engine.begin() as connection:
            connection.execute(text("ALTER TABLE projects ADD COLUMN portfolio_id INTEGER REFERENCES portfolios(id) ON DELETE SET NULL"))

    if "content_type" not in project_columns:
        return

    portfolio_fields = (
        "slug", "title", "category", "year", "project_type", "summary", "detail_html", "problem",
        "approach_json", "outcome",
        "tools_json", "metric", "tone", "cover_image", "featured", "is_published", "sort_order",
        "created_at", "updated_at",
    )
    with engine.begin() as connection:
        rows = connection.execute(text("SELECT * FROM projects")).mappings().all()
        for row in rows:
            portfolio = connection.execute(
                text("SELECT id FROM portfolios WHERE slug = :slug"), {"slug": row["slug"]}
            ).first()
            if not portfolio:
                values = {field: row[field] for field in portfolio_fields}
                values["id"] = row["id"]
                portfolios = Table("portfolios", MetaData(), autoload_with=connection)
                connection.execute(portfolios.insert().values(**values))
                portfolio_id = row["id"]
                gallery_exists = False
            else:
                portfolio_id = portfolio.id
                gallery_exists = connection.execute(
                    text("SELECT 1 FROM portfolio_gallery_images WHERE portfolio_id = :id LIMIT 1"),
                    {"id": portfolio_id},
                ).first() is not None

            if not gallery_exists:
                images = connection.execute(
                    text("SELECT id, image_url, alt_text, sort_order FROM project_gallery_images WHERE project_id = :id"),
                    {"id": row["id"]},
                ).mappings().all()
                for image in images:
                    connection.execute(
                        text("""INSERT INTO portfolio_gallery_images
                            (id, portfolio_id, image_url, alt_text, sort_order)
                            VALUES (:id, :portfolio_id, :image_url, :alt_text, :sort_order)"""),
                        {**image, "portfolio_id": portfolio_id},
                    )

            if row["content_type"] == "portfolio":
                connection.execute(
                    text("DELETE FROM project_gallery_images WHERE project_id = :id"), {"id": row["id"]}
                )
                connection.execute(text("DELETE FROM projects WHERE id = :id"), {"id": row["id"]})
            else:
                connection.execute(
                    text("UPDATE projects SET portfolio_id = :portfolio_id WHERE id = :id"),
                    {"portfolio_id": portfolio_id, "id": row["id"]},
                )

@asynccontextmanager
async def lifespan(app:FastAPI):
    validate_production_configuration(settings)
    Base.metadata.create_all(bind=engine)
    upgrade_additive_schema(engine)
    skill_columns = {column["name"] for column in inspect(engine).get_columns("skills")}
    if "kind" not in skill_columns:
        with engine.begin() as connection:
            connection.execute(text("ALTER TABLE skills ADD COLUMN kind VARCHAR(20) NOT NULL DEFAULT 'capability'"))
    migrate_legacy_work()
    db=SessionLocal()
    try:
        seed_database(db)
        backfill_indonesian_translations(db)
    finally: db.close()
    settings.uploads_path.mkdir(parents=True,exist_ok=True)
    yield

app=FastAPI(title=settings.app_name,version="1.0.0",description="REST API untuk mengelola konten website Data Analyst Portfolio.",lifespan=lifespan)
app.add_middleware(CORSMiddleware,allow_origins=settings.origins,allow_credentials=False,allow_methods=["GET","POST","PUT","PATCH","DELETE","OPTIONS"],allow_headers=["Authorization","Content-Type"],expose_headers=["Content-Disposition"])

@app.middleware("http")
async def security_response_headers(request, call_next):
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
    if request.url.path.startswith(("/api/admin", "/api/auth")):
        response.headers["Cache-Control"] = "no-store"
    return response

app.include_router(auth.router)
app.include_router(public.router)
app.include_router(admin.router)
app.mount("/uploads",StaticFiles(directory=settings.uploads_path),name="uploads")

@app.get("/api/health",tags=["System"])
def health(): return {"status":"ok","service":settings.app_name}
