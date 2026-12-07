import json
import os
import shutil
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from io import BytesIO
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from PIL import Image
import jwt
from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import Session

TEST_ROOT = Path(tempfile.mkdtemp(prefix="portfolio-api-test-"))
TEST_DATABASE = TEST_ROOT / "portfolio-test.db"
os.environ.update({
    "DATABASE_URL": f"sqlite:///{TEST_DATABASE.as_posix()}",
    "SECRET_KEY": "test-secret-key-with-at-least-thirty-two-characters",
    "ADMIN_USERNAME": "test-admin",
    "ADMIN_PASSWORD": "Test-Admin-Password-0123!",
    "UPLOAD_DIR": str(TEST_ROOT / "uploads"),
    "ENVIRONMENT": "test",
})

from fastapi import HTTPException
from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.database import Base, engine as app_engine
from backend.app.migrations import backfill_indonesian_translations, upgrade_additive_schema
from backend.app.models import (
    AdminUser, PageContent, PageTranslation, Project, ProjectSection,
    ProjectContentBlock, ProjectResource,
)
from backend.app.routers.public import localized_content
from backend.app.seed import seed_default_pages
from backend.app.rate_limit import InMemoryRateLimiter, rate_limiter
from backend.app.config import Settings, validate_production_configuration
from backend.app.security import hash_password, settings as security_settings


class PortfolioApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client_context = TestClient(app)
        cls.client = cls.client_context.__enter__()
        response = cls.client.post("/api/auth/login", json={
            "username": "test-admin",
            "password": "Test-Admin-Password-0123!",
        })
        if response.status_code != 200:
            raise AssertionError(f"Test admin login failed: {response.text}")
        cls.token = response.json()["access_token"]
        cls.headers = {"Authorization": f"Bearer {cls.token}"}

    @classmethod
    def tearDownClass(cls):
        cls.client_context.__exit__(None, None, None)
        app_engine.dispose()
        shutil.rmtree(TEST_ROOT)

    def test_additive_upgrade_preserves_legacy_project_and_backfills_indonesian(self):
        legacy_database = TEST_ROOT / "legacy-project.db"
        engine = create_engine(f"sqlite:///{legacy_database.as_posix()}")
        with engine.begin() as connection:
            connection.execute(text("""
                CREATE TABLE projects (
                    id INTEGER PRIMARY KEY,
                    slug VARCHAR(180) NOT NULL,
                    title VARCHAR(180) NOT NULL,
                    category VARCHAR(80) NOT NULL DEFAULT 'Data Analysis',
                    year VARCHAR(10) NOT NULL DEFAULT '2026',
                    project_type VARCHAR(120) NOT NULL DEFAULT 'Business Intelligence',
                    summary TEXT NOT NULL DEFAULT '',
                    detail_html TEXT NOT NULL DEFAULT '',
                    portfolio_id INTEGER,
                    problem TEXT NOT NULL DEFAULT '',
                    approach_json TEXT NOT NULL DEFAULT '[]',
                    outcome TEXT NOT NULL DEFAULT '',
                    tools_json TEXT NOT NULL DEFAULT '[]',
                    metric VARCHAR(255) NOT NULL DEFAULT '',
                    tone VARCHAR(30) NOT NULL DEFAULT 'green',
                    cover_image VARCHAR(500) NOT NULL DEFAULT '',
                    featured BOOLEAN NOT NULL DEFAULT 0,
                    is_published BOOLEAN NOT NULL DEFAULT 0,
                    sort_order INTEGER NOT NULL DEFAULT 0,
                    created_at DATETIME,
                    updated_at DATETIME
                )
            """))
            connection.execute(text("""
                INSERT INTO projects (id, slug, title, summary, problem)
                VALUES (1, 'legacy-case', 'Legacy analysis', 'Preserve this summary', 'Existing problem')
            """))
        Base.metadata.create_all(engine)
        upgrade_additive_schema(engine)
        db = Session(engine)
        try:
            backfill_indonesian_translations(db)
        finally:
            db.close()
        with engine.connect() as connection:
            row = connection.execute(text("""
                SELECT title, summary, problem, industry FROM projects WHERE id = 1
            """)).one()
            translation = connection.execute(text("""
                SELECT language_code, content FROM project_translations WHERE project_id = 1
            """)).one()
        engine.dispose()
        self.assertEqual(tuple(row), ("Legacy analysis", "Preserve this summary", "Existing problem", None))
        self.assertEqual(translation.language_code, "id")
        self.assertEqual(json.loads(translation.content)["title"], "Legacy analysis")

    def test_default_pages_are_bilingual_and_custom_page_content_is_preserved(self):
        database = TEST_ROOT / "default-pages.db"
        engine = create_engine(f"sqlite:///{database.as_posix()}")
        Base.metadata.create_all(engine)
        db = Session(engine)
        try:
            page = PageContent(
                slug="projects",
                title="Behind every chart, a question.",
                subtitle="Studi kasus analisis data.",
                body="Konteks masalah, pendekatan, dan hasil proyek.",
            )
            custom_page = PageContent(
                slug="contact",
                title="Custom contact title",
                subtitle="Custom subtitle",
                body="Custom body",
            )
            db.add_all([page, custom_page])
            db.flush()
            db.add(PageTranslation(
                page_id=page.id,
                language_code="id",
                content={
                    "title": "Behind every chart, a question.",
                    "subtitle": "Studi kasus analisis data.",
                    "body": "Konteks masalah, pendekatan, dan hasil proyek.",
                },
            ))
            db.commit()
            seed_default_pages(db)

            base = {"title": page.title, "subtitle": page.subtitle, "body": page.body}
            project_id = localized_content(db, "page", page.id, "id", base)
            project_en = localized_content(db, "page", page.id, "en", base)
            self.assertEqual(project_id["title"], "Di balik setiap grafik, ada pertanyaan.")
            self.assertFalse(project_id["translation_status"]["is_fallback"])
            self.assertEqual(project_en["title"], "Behind every chart, a question.")
            self.assertFalse(project_en["translation_status"]["is_fallback"])

            db.refresh(custom_page)
            self.assertEqual(
                (custom_page.title, custom_page.subtitle, custom_page.body),
                ("Custom contact title", "Custom subtitle", "Custom body"),
            )
        finally:
            db.close()
            engine.dispose()

    def test_public_site_localizes_and_falls_back_without_losing_records(self):
        id_site = self.client.get("/api/public/site?lang=id")
        en_site = self.client.get("/api/public/site?lang=en")
        self.assertEqual(id_site.status_code, 200)
        self.assertEqual(en_site.status_code, 200)
        self.assertEqual(id_site.json()["language"], "id")
        self.assertEqual(en_site.json()["profile"]["translation_status"]["used"], "id")
        self.assertTrue(en_site.json()["profile"]["translation_status"]["is_fallback"])
        self.assertEqual(len(id_site.json()["pages"]), 5)
        self.assertTrue(all(not page["translation_status"]["is_fallback"] for page in id_site.json()["pages"]))
        self.assertTrue(all(not page["translation_status"]["is_fallback"] for page in en_site.json()["pages"]))

    def test_public_site_query_count_stays_bounded_as_project_content_grows(self):
        def count_site_queries():
            statements = []
            def record_query(connection, cursor, statement, parameters, context, executemany):
                if statement.lstrip().upper().startswith(("SELECT", "WITH")):
                    statements.append(statement)

            event.listen(app_engine, "before_cursor_execute", record_query)
            try:
                response = self.client.get("/api/public/site?lang=id")
            finally:
                event.remove(app_engine, "before_cursor_execute", record_query)
            self.assertEqual(response.status_code, 200, response.text)
            return len(statements)

        baseline = count_site_queries()
        db = Session(app_engine)
        try:
            for index in range(4):
                project = Project(
                    slug=f"query-budget-{index}",
                    title=f"Query budget {index}",
                    summary="Query budget fixture",
                    is_published=True,
                )
                section = ProjectSection(
                    title=f"Section {index}", is_visible=True, is_published=True,
                )
                section.blocks.append(ProjectContentBlock(
                    title=f"Block {index}", content="Fixture content", is_visible=True,
                ))
                project.sections.append(section)
                project.resources.append(ProjectResource(
                    label=f"Resource {index}", is_published=True,
                ))
                db.add(project)
            db.commit()
        finally:
            db.close()

        expanded = count_site_queries()
        self.assertLessEqual(expanded, baseline + 2)

    def test_translation_crud_is_independent_for_both_languages(self):
        page = self.client.get("/api/admin/pages", headers=self.headers).json()[0]
        id_content = {"title": "Beranda Uji", "subtitle": "Bahasa Indonesia", "body": "Deskripsi Indonesia"}
        en_content = {"title": "Test Home", "subtitle": "English", "body": "English description"}
        for language, content in (("id", id_content), ("en", en_content)):
            response = self.client.put(
                f"/api/admin/translations/page/{page['id']}/{language}",
                headers=self.headers,
                json={"content": content},
            )
            self.assertEqual(response.status_code, 200, response.text)
            self.assertTrue(response.json()["is_complete"])
        id_page = self.client.get("/api/public/site?lang=id").json()["pages"][0]
        en_page = self.client.get("/api/public/site?lang=en").json()["pages"][0]
        self.assertEqual(id_page["title"], "Beranda Uji")
        self.assertEqual(en_page["title"], "Test Home")
        self.assertEqual(self.client.get(
            f"/api/admin/translations/page/{page['id']}", headers=self.headers
        ).json()["languages"]["id"]["content"]["body"], "Deskripsi Indonesia")
        partial_translation = self.client.put(
            f"/api/admin/translations/page/{page['id']}/en",
            headers=self.headers,
            json={"content": {"title": "Partial translation"}},
        )
        self.assertEqual(partial_translation.status_code, 200, partial_translation.text)
        partial_page = next(item for item in self.client.get(
            "/api/public/site?lang=en"
        ).json()["pages"] if item["slug"] == page["slug"])
        self.assertTrue(partial_page["translation_status"]["is_fallback"])
        self.assertFalse(partial_page["translation_status"]["is_complete"])
        self.assertEqual(partial_page["translation_status"]["missing_fields"], ["subtitle", "body"])
        self.assertEqual(partial_page["subtitle"], page["subtitle"])

    def test_project_structured_case_study_and_translations(self):
        invalid = self.client.post("/api/admin/projects", headers=self.headers, json={
            "slug": "bad-dates", "title": "Bad dates", "start_date": "2026-03-01",
            "completion_date": "2026-02-01",
        })
        self.assertEqual(invalid.status_code, 422)

        payload = {
            "slug": "structured-test", "title": "Legacy ID title", "summary": "Legacy summary",
            "category": "Data Analysis", "year": "2026", "is_published": False,
            "industry": "Retail", "duration": "3 weeks",
            "dataset_info": {"title": "Transactions", "records_count": 120, "file_format": "CSV"},
            "data_preparation": {"cleaning": "Removed duplicate transaction rows"},
            "methodology": {"analytical_approach": "Compare monthly sales"},
            "findings": [{"title": "Seasonal pattern", "description": "Visible in Q2"}],
            "recommendations": [{"title": "Review stock", "priority": "high"}],
            "outcomes": {"conclusion": "Plan inventory around seasonal demand"},
        }
        created = self.client.post("/api/admin/projects", headers=self.headers, json=payload)
        self.assertEqual(created.status_code, 201, created.text)
        project_id = created.json()["id"]
        self.assertEqual(created.json()["dataset_info"]["title"], "Transactions")
        self.assertEqual(created.json()["data_preparation"]["cleaning"], "Removed duplicate transaction rows")
        self.assertEqual(created.json()["methodology"]["analytical_approach"], "Compare monthly sales")
        self.assertEqual(created.json()["findings"][0]["title"], "Seasonal pattern")
        self.assertEqual(created.json()["recommendations"][0]["priority"], "high")
        self.assertEqual(created.json()["outcomes"]["conclusion"], "Plan inventory around seasonal demand")
        id_content = {
            "title": "Analisis Penjualan", "summary": "Ringkasan Indonesia",
            "problem_statement": "Masalah bisnis", "objectives": ["Memahami tren"],
            "dataset_info": {"title": "Transaksi", "records_count": 120, "file_format": "CSV"},
            "findings": [{"title": "Pola musiman", "description": "Terlihat pada kuartal kedua", "evidence": "Rekap bulanan"}],
            "recommendations": [{"title": "Tinjau stok", "priority": "high", "expected_impact": "Mengurangi stockout"}],
            "visualizations": [{"title": "Tren bulanan", "media_reference": "/uploads/chart.png", "alt_text": "Grafik tren"}],
            "references": [{"title": "Data source", "url": "https://example.com/data", "resource_type": "dataset"}],
            "outcomes": {"conclusion": "Ringkasan kesimpulan"},
        }
        en_content = {
            "title": "Sales Analysis", "summary": "English summary",
            "problem_statement": "Business problem", "objectives": ["Understand trends"],
            "dataset_info": {"title": "Transactions", "records_count": 120, "file_format": "CSV"},
            "findings": [{"title": "Seasonal pattern", "description": "Visible in Q2"}],
            "recommendations": [{"title": "Review stock", "priority": "high"}],
            "visualizations": [{"title": "Monthly trend", "alt_text": "Trend chart"}],
            "references": [{"title": "Data source", "url": "https://example.com/data"}],
            "outcomes": {"conclusion": "Conclusion"},
        }
        for language, content in (("id", id_content), ("en", en_content)):
            response = self.client.put(
                f"/api/admin/translations/project/{project_id}/{language}",
                headers=self.headers,
                json={"content": content},
            )
            self.assertEqual(response.status_code, 200, response.text)

        self.assertFalse(any(item["slug"] == "structured-test" for item in self.client.get(
            "/api/public/site?lang=en"
        ).json()["projects"]))
        payload.update(is_published=True)
        updated = self.client.put(
            f"/api/admin/projects/{project_id}", headers=self.headers, json=payload
        )
        self.assertEqual(updated.status_code, 200, updated.text)
        en_project = next(item for item in self.client.get(
            "/api/public/site?lang=en"
        ).json()["projects"] if item["id"] == project_id)
        id_project = next(item for item in self.client.get(
            "/api/public/site?lang=id"
        ).json()["projects"] if item["id"] == project_id)
        self.assertEqual(en_project["title"], "Sales Analysis")
        self.assertEqual(id_project["title"], "Analisis Penjualan")
        self.assertEqual(en_project["dataset_info"]["title"], "Transactions")
        self.assertEqual(en_project["findings"][0]["title"], "Seasonal pattern")
        self.assertEqual(en_project["recommendations"][0]["priority"], "high")
        self.assertEqual(en_project["visualizations"][0]["alt_text"], "Trend chart")
        self.assertEqual(en_project["references"][0]["title"], "Data source")

        self.assertEqual(self.client.delete(
            f"/api/admin/projects/{project_id}", headers=self.headers
        ).status_code, 204)
        self.assertEqual(self.client.get(
            f"/api/admin/translations/project/{project_id}", headers=self.headers
        ).status_code, 404)

    def test_project_schema_boundaries_duplicate_slugs_and_missing_ids(self):
        base = {
            "slug": "qa-boundary", "title": "Boundary test", "is_published": False,
            "detail_html": '<p onclick="x()">Safe<script>alert(1)</script></p><a href="javascript:alert(1)">bad</a><a href="https://example.com">good</a>',
        }
        self.assertEqual(self.client.post(
            "/api/admin/projects", headers=self.headers, json={**base, "unknown_field": "reject"}
        ).status_code, 422)
        self.assertEqual(self.client.post(
            "/api/admin/projects", headers=self.headers, json={"slug": "bad slug", "title": "Invalid"}
        ).status_code, 422)
        self.assertEqual(self.client.post(
            "/api/admin/projects", headers=self.headers, json={"slug": "empty-title", "title": ""}
        ).status_code, 422)
        created = self.client.post("/api/admin/projects", headers=self.headers, json=base)
        self.assertEqual(created.status_code, 201, created.text)
        self.assertNotIn("<script", created.json()["detail_html"].lower())
        self.assertNotIn("onclick", created.json()["detail_html"].lower())
        self.assertNotIn("javascript:", created.json()["detail_html"].lower())
        self.assertIn('href="https://example.com"', created.json()["detail_html"])
        self.assertEqual(self.client.post(
            "/api/admin/projects", headers=self.headers, json=base
        ).status_code, 409)
        missing = 987654321
        self.assertEqual(self.client.put(
            f"/api/admin/projects/{missing}", headers=self.headers, json={**base, "slug": "other"}
        ).status_code, 404)
        self.assertEqual(self.client.delete(f"/api/admin/projects/{missing}", headers=self.headers).status_code, 404)
        wrong_portfolio = self.client.post(
            "/api/admin/projects", headers=self.headers,
            json={**base, "slug": "wrong-portfolio", "portfolio_id": missing},
        )
        self.assertEqual(wrong_portfolio.status_code, 404)
        wrong_content_type = self.client.post(
            "/api/admin/projects", headers={**self.headers, "Content-Type": "text/plain"}, content="not-json"
        )
        self.assertEqual(wrong_content_type.status_code, 422)

    def test_admin_requires_auth_and_rejects_unknown_translation_fields(self):
        self.assertEqual(self.client.get("/api/admin/overview").status_code, 401)
        self.assertEqual(self.client.get("/api/admin/overview", headers={"Authorization": "Bearer invalid"}).status_code, 401)
        expired = jwt.encode(
            {"sub": "test-admin", "exp": datetime.now(timezone.utc) - timedelta(seconds=1)},
            security_settings.secret_key,
            algorithm="HS256",
        )
        self.assertEqual(self.client.get("/api/admin/overview", headers={"Authorization": f"Bearer {expired}"}).status_code, 401)
        inactive = AdminUser(username="inactive-test-admin", password_hash=hash_password("Inactive-Test-Password-123!"), is_active=False)
        with app_engine.begin() as connection:
            connection.execute(AdminUser.__table__.insert().values(
                username=inactive.username,
                password_hash=inactive.password_hash,
                is_active=False,
            ))
        inactive_token = jwt.encode(
            {"sub": inactive.username, "exp": datetime.now(timezone.utc) + timedelta(minutes=5)},
            security_settings.secret_key,
            algorithm="HS256",
        )
        self.assertEqual(self.client.get("/api/admin/overview", headers={"Authorization": f"Bearer {inactive_token}"}).status_code, 401)
        self.assertEqual(self.client.get("/api/admin/overview", headers=self.headers).status_code, 200)
        page = self.client.get("/api/admin/pages", headers=self.headers).json()[0]
        response = self.client.put(
            f"/api/admin/translations/page/{page['id']}/en",
            headers=self.headers,
            json={"content": {"title": "valid", "unexpected": "not allowed"}},
        )
        self.assertEqual(response.status_code, 422)
        self.assertEqual(self.client.get("/api/public/site?lang=fr").status_code, 422)

    def test_project_dynamic_content_crud_and_public_visibility(self):
        project = self.client.post("/api/admin/projects", headers=self.headers, json={
            "slug": "dynamic-content-test",
            "title": "Dynamic content test",
            "summary": "Dynamic content summary",
            "is_published": True,
        })
        self.assertEqual(project.status_code, 201, project.text)
        project_id = project.json()["id"]

        category = self.client.post(
            "/api/admin/portfolio-categories",
            headers=self.headers,
            json={"name": "Retail analytics", "slug": "retail-analytics"},
        )
        self.assertEqual(category.status_code, 201, category.text)
        specialization = self.client.post(
            "/api/admin/portfolio-specializations",
            headers=self.headers,
            json={
                "category_id": category.json()["id"],
                "name": "Sales forecasting",
                "slug": "sales-forecasting",
            },
        )
        self.assertEqual(specialization.status_code, 201, specialization.text)
        assigned_category = self.client.post(
            f"/api/admin/projects/{project_id}/categories",
            headers=self.headers,
            json={"category_ids": [category.json()["id"]]},
        )
        self.assertEqual(assigned_category.status_code, 200, assigned_category.text)
        assigned_specialization = self.client.post(
            f"/api/admin/projects/{project_id}/specializations",
            headers=self.headers,
            json={"specialization_ids": [specialization.json()["id"]]},
        )
        self.assertEqual(assigned_specialization.status_code, 200, assigned_specialization.text)
        technology = self.client.post(
            "/api/admin/technologies",
            headers=self.headers,
            json={"name": "Python", "slug": "python"},
        )
        self.assertEqual(technology.status_code, 201, technology.text)
        methodology = self.client.post(
            "/api/admin/methodologies",
            headers=self.headers,
            json={"name": "Cohort analysis", "slug": "cohort-analysis"},
        )
        self.assertEqual(methodology.status_code, 201, methodology.text)
        assigned_technology = self.client.post(
            f"/api/admin/projects/{project_id}/technologies",
            headers=self.headers,
            json={"technology_ids": [technology.json()["id"]]},
        )
        self.assertEqual(assigned_technology.status_code, 200, assigned_technology.text)
        assigned_methodology = self.client.post(
            f"/api/admin/projects/{project_id}/methodologies",
            headers=self.headers,
            json={"methodology_ids": [methodology.json()["id"]]},
        )
        self.assertEqual(assigned_methodology.status_code, 200, assigned_methodology.text)

        section = self.client.post(
            f"/api/admin/projects/{project_id}/sections",
            headers=self.headers,
            json={
                "title": "Analysis",
                "slug": "analysis",
                "description": "Analysis details",
                "display_order": 1,
                "is_visible": True,
                "is_published": True,
            },
        )
        self.assertEqual(section.status_code, 201, section.text)
        section_id = section.json()["id"]

        block = self.client.post(
            f"/api/admin/project-sections/{section_id}/blocks",
            headers=self.headers,
            json={
                "block_type": "rich_text",
                "title": "Key finding",
                "content": "<p>Initial finding</p>",
                "is_visible": True,
            },
        )
        self.assertEqual(block.status_code, 201, block.text)
        block_id = block.json()["id"]
        updated_block = self.client.put(
            f"/api/admin/project-content-blocks/{block_id}",
            headers=self.headers,
            json={
                "block_type": "rich_text",
                "title": "Key finding",
                "content": "<p>Updated finding</p>",
                "is_visible": True,
            },
        )
        self.assertEqual(updated_block.status_code, 200, updated_block.text)

        hidden_block = self.client.post(
            f"/api/admin/project-sections/{section_id}/blocks",
            headers=self.headers,
            json={"block_type": "text", "content": "Hidden", "is_visible": False},
        )
        self.assertEqual(hidden_block.status_code, 201, hidden_block.text)

        resource = self.client.post(
            f"/api/admin/projects/{project_id}/resources",
            headers=self.headers,
            json={
                "label": "Dataset",
                "url": "https://example.com/data",
                "resource_type": "dataset",
                "is_published": True,
            },
        )
        self.assertEqual(resource.status_code, 201, resource.text)
        hidden_resource = self.client.post(
            f"/api/admin/projects/{project_id}/resources",
            headers=self.headers,
            json={"label": "Draft resource", "is_published": False},
        )
        self.assertEqual(hidden_resource.status_code, 201, hidden_resource.text)

        admin_sections = self.client.get(
            f"/api/admin/projects/{project_id}/sections", headers=self.headers
        )
        self.assertEqual(admin_sections.status_code, 200, admin_sections.text)
        self.assertEqual(len(admin_sections.json()[0]["blocks"]), 2)

        public_project = next(
            item for item in self.client.get("/api/public/site?lang=id").json()["projects"]
            if item["id"] == project_id
        )
        self.assertEqual(len(public_project["sections"]), 1)
        self.assertEqual(
            public_project["sections"][0]["blocks"][0]["content"],
            "<p>Updated finding</p>",
        )
        self.assertEqual([item["label"] for item in public_project["resources"]], ["Dataset"])
        self.assertEqual([item["name"] for item in public_project["categories"]], ["Retail analytics"])
        self.assertEqual([item["name"] for item in public_project["specializations"]], ["Sales forecasting"])
        self.assertEqual([item["name"] for item in public_project["technologies"]], ["Python"])
        self.assertEqual([item["name"] for item in public_project["methodologies"]], ["Cohort analysis"])

        updated_section = self.client.put(
            f"/api/admin/project-sections/{section_id}",
            headers=self.headers,
            json={
                "title": "Updated analysis",
                "slug": "updated-analysis",
                "description": "Revised details",
                "display_order": 2,
                "is_visible": True,
                "is_published": False,
                "layout": "wide",
            },
        )
        self.assertEqual(updated_section.status_code, 200, updated_section.text)
        self.assertEqual(updated_section.json()["layout"], "wide")
        hidden_project = next(
            item for item in self.client.get("/api/public/site?lang=id").json()["projects"]
            if item["id"] == project_id
        )
        self.assertEqual(hidden_project["sections"], [])

        updated_resource = self.client.put(
            f"/api/admin/project-resources/{resource.json()['id']}",
            headers=self.headers,
            json={
                "label": "Updated dataset",
                "url": "https://example.com/updated-data",
                "resource_type": "dataset",
                "description": "Updated dataset description",
                "is_published": True,
            },
        )
        self.assertEqual(updated_resource.status_code, 200, updated_resource.text)
        visible_project = next(
            item for item in self.client.get("/api/public/site?lang=id").json()["projects"]
            if item["id"] == project_id
        )
        self.assertEqual([item["label"] for item in visible_project["resources"]], ["Updated dataset"])
        self.assertEqual(
            visible_project["resources"][0]["description"],
            "Updated dataset description",
        )

        self.assertEqual(
            self.client.delete(
                f"/api/admin/project-content-blocks/{block_id}", headers=self.headers
            ).status_code,
            204,
        )
        self.assertEqual(
            self.client.delete(
                f"/api/admin/project-resources/{resource.json()['id']}",
                headers=self.headers,
            ).status_code,
            204,
        )
        self.assertEqual(
            self.client.delete(
                f"/api/admin/project-sections/{section_id}", headers=self.headers
            ).status_code,
            204,
        )
        self.assertEqual(
            self.client.get(
                f"/api/admin/projects/{project_id}/sections", headers=self.headers
            ).json(),
            [],
        )
        final_project = next(
            item for item in self.client.get("/api/public/site?lang=id").json()["projects"]
            if item["id"] == project_id
        )
        self.assertEqual(final_project["sections"], [])
        self.assertEqual(final_project["resources"], [])

    def test_catalog_schema_is_added_for_legacy_database(self):
        legacy_database = TEST_ROOT / "legacy-catalog.db"
        engine = create_engine(f"sqlite:///{legacy_database.as_posix()}")
        with engine.begin() as connection:
            connection.execute(text("""
                CREATE TABLE projects (
                    id INTEGER PRIMARY KEY,
                    slug VARCHAR(180) NOT NULL,
                    title VARCHAR(180) NOT NULL,
                    summary TEXT NOT NULL DEFAULT '',
                    detail_html TEXT NOT NULL DEFAULT '',
                    problem TEXT NOT NULL DEFAULT '',
                    outcome TEXT NOT NULL DEFAULT '',
                    cover_image VARCHAR(500) NOT NULL DEFAULT '',
                    featured BOOLEAN NOT NULL DEFAULT 0,
                    is_published BOOLEAN NOT NULL DEFAULT 0,
                    sort_order INTEGER NOT NULL DEFAULT 0,
                    created_at DATETIME,
                    updated_at DATETIME
                )
            """))
        upgrade_additive_schema(engine)
        upgrade_additive_schema(engine)
        with engine.connect() as connection:
            tables = set(connection.execute(text("""
                SELECT name FROM sqlite_master
                WHERE type = 'table'
                AND name IN (
                    'portfolio_categories', 'portfolio_specializations', 'technologies',
                    'project_types', 'methodologies', 'project_categories', 'project_specializations',
                    'project_technologies', 'project_skills', 'project_methodologies',
                    'project_sections', 'project_content_blocks', 'project_resources', 'media_assets'
                )
            """)).scalars().all())
        engine.dispose()
        self.assertTrue({'portfolio_categories', 'portfolio_specializations', 'technologies', 'project_sections'} <= tables)

    def test_contact_response_matches_selected_language(self):
        response = self.client.post("/api/public/contact", json={
            "name": "Test Visitor", "email": "visitor@example.com",
            "message": "A valid test message", "language_code": "en",
        })
        self.assertEqual(response.status_code, 201, response.text)
        self.assertIn("Message received", response.json()["message"])

    def test_public_site_only_exposes_explicitly_public_settings(self):
        for key, value in (("smtp.password", "do-not-expose"), ("public.theme", "forest")):
            response = self.client.put(
                "/api/admin/settings", headers=self.headers, json={"key": key, "value": value}
            )
            self.assertEqual(response.status_code, 200, response.text)
        public_settings = self.client.get("/api/public/site?lang=id").json()["settings"]
        self.assertEqual(public_settings, {"public.theme": "forest"})
        serialized = self.client.get("/api/public/site?lang=id").json()
        self.assertNotIn("password_hash", json.dumps(serialized))
        self.assertNotIn("smtp.password", serialized["settings"])

    def test_cors_preflight_allows_configured_frontend_origin(self):
        response = self.client.options(
            "/api/public/site?lang=id",
            headers={
                "Origin": "http://localhost:5173",
                "Access-Control-Request-Method": "GET",
                "Access-Control-Request-Headers": "authorization,content-type",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers.get("access-control-allow-origin"), "http://localhost:5173")

    def test_security_headers_and_sensitive_api_no_store(self):
        response = self.client.get("/api/health")
        self.assertEqual(response.headers.get("x-content-type-options"), "nosniff")
        self.assertEqual(response.headers.get("x-frame-options"), "DENY")
        self.assertEqual(response.headers.get("referrer-policy"), "strict-origin-when-cross-origin")
        admin_response = self.client.get("/api/admin/overview", headers=self.headers)
        self.assertEqual(admin_response.headers.get("cache-control"), "no-store")

    def test_login_and_contact_are_rate_limited(self):
        rate_limiter.clear()
        login_payload = {"username": "test-admin", "password": "wrong"}
        for _ in range(5):
            self.assertEqual(self.client.post("/api/auth/login", json=login_payload).status_code, 401)
        limited_login = self.client.post("/api/auth/login", json=login_payload)
        self.assertEqual(limited_login.status_code, 429)
        self.assertGreater(int(limited_login.headers["Retry-After"]), 0)

        rate_limiter.clear()
        contact_payload = {
            "name": "Rate limit visitor", "email": "visitor@example.com",
            "message": "A test message", "language_code": "en",
        }
        for _ in range(5):
            self.assertEqual(self.client.post("/api/public/contact", json=contact_payload).status_code, 201)
        limited_contact = self.client.post("/api/public/contact", json=contact_payload)
        self.assertEqual(limited_contact.status_code, 429)

    def test_rate_limiter_capacity_is_bounded_and_preserves_each_bucket_window(self):
        def request_from(ip):
            return SimpleNamespace(client=SimpleNamespace(host=ip))

        limiter = InMemoryRateLimiter(max_entries=2)
        with patch("backend.app.rate_limit.monotonic", side_effect=[0.0, 0.0, 700.0, 701.0]):
            limiter.check(request_from("10.0.0.1"), "login", limit=1, window_seconds=900)
            limiter.check(request_from("10.0.0.2"), "contact", limit=1, window_seconds=600)
            limiter.check(request_from("10.0.0.3"), "contact", limit=1, window_seconds=600)
            self.assertLessEqual(len(limiter._events), 2)
            with self.assertRaises(HTTPException) as limited_login:
                limiter.check(request_from("10.0.0.1"), "login", limit=1, window_seconds=900)
        self.assertEqual(limited_login.exception.status_code, 429)

        full_limiter = InMemoryRateLimiter(max_entries=1)
        full_limiter.check(request_from("10.0.0.1"), "login", limit=5, window_seconds=900)
        with self.assertRaises(HTTPException) as capacity_limited:
            full_limiter.check(request_from("10.0.0.2"), "login", limit=5, window_seconds=900)
        self.assertEqual(capacity_limited.exception.status_code, 429)
        self.assertEqual(len(full_limiter._events), 1)

    def test_upload_requires_auth_and_rejects_corrupt_or_mismatched_images(self):
        upload_dir = Path(os.environ["UPLOAD_DIR"])
        files_before = set(upload_dir.iterdir())
        self.assertEqual(self.client.post(
            "/api/admin/upload", files={"file": ("x.png", b"x", "image/png")}
        ).status_code, 401)
        self.assertEqual(self.client.post(
            "/api/admin/upload", headers=self.headers,
            files={"file": ("empty.png", b"", "image/png")},
        ).status_code, 415)
        self.assertEqual(self.client.post(
            "/api/admin/upload", headers=self.headers,
            files={"file": ("truncated.png", b"\x89PNG\r\n\x1a\n", "image/png")},
        ).status_code, 415)
        self.assertEqual(self.client.post(
            "/api/admin/upload", headers=self.headers,
            files={"file": ("spoof.jpg", b"not an image", "image/jpeg")},
        ).status_code, 415)
        self.assertEqual(set(upload_dir.iterdir()), files_before)

    def test_upload_reencodes_valid_images_and_enforces_size_and_pixel_limits(self):
        source = BytesIO()
        Image.new("RGB", (8, 6), color="red").save(source, format="PNG")
        response = self.client.post(
            "/api/admin/upload", headers=self.headers,
            files={"file": ("valid.png", source.getvalue(), "image/png")},
        )
        self.assertEqual(response.status_code, 200, response.text)
        stored_path = Path(os.environ["UPLOAD_DIR"]) / response.json()["filename"]
        with Image.open(stored_path) as image:
            self.assertEqual((image.format, image.size), ("PNG", (8, 6)))
        stored_path.unlink()

        for image_format, mime_type, suffix in (
            ("JPEG", "image/jpeg", "jpg"),
            ("WEBP", "image/webp", "webp"),
            ("GIF", "image/gif", "gif"),
        ):
            supported = BytesIO()
            Image.new("RGB", (4, 3), color="green").save(supported, format=image_format)
            response = self.client.post(
                "/api/admin/upload", headers=self.headers,
                files={"file": (f"valid.{suffix}", supported.getvalue(), mime_type)},
            )
            self.assertEqual(response.status_code, 200, response.text)
            path = Path(os.environ["UPLOAD_DIR"]) / response.json()["filename"]
            with Image.open(path) as image:
                self.assertEqual(image.format, image_format)
            path.unlink()

        animated = BytesIO()
        Image.new("RGB", (2, 2), color="red").save(
            animated, format="GIF", save_all=True,
            append_images=[Image.new("RGB", (2, 2), color="blue")], duration=100, loop=0,
        )
        response = self.client.post(
            "/api/admin/upload", headers=self.headers,
            files={"file": ("animated.gif", animated.getvalue(), "image/gif")},
        )
        self.assertEqual(response.status_code, 200, response.text)
        path = Path(os.environ["UPLOAD_DIR"]) / response.json()["filename"]
        with Image.open(path) as image:
            self.assertEqual(image.n_frames, 2)
        path.unlink()

        oversized = self.client.post(
            "/api/admin/upload", headers=self.headers,
            files={"file": ("big.png", b"\x89PNG\r\n\x1a\n" + b"x" * (8 * 1024 * 1024), "image/png")},
        )
        self.assertEqual(oversized.status_code, 413)

        huge = BytesIO()
        Image.new("RGB", (1, 1), color="blue").save(huge, format="PNG")
        payload = bytearray(huge.getvalue())
        payload[16:24] = (5001).to_bytes(4, "big") * 2
        from zlib import crc32
        payload[29:33] = crc32(payload[12:29]).to_bytes(4, "big")
        dimensions = self.client.post(
            "/api/admin/upload", headers=self.headers,
            files={"file": ("huge.png", bytes(payload), "image/png")},
        )
        self.assertEqual(dimensions.status_code, 413, dimensions.text)

    def test_production_configuration_rejects_default_credentials(self):
        with self.assertRaises(RuntimeError):
            validate_production_configuration(Settings(
                environment="production",
                secret_key="development-only-change-this-secret-key",
                admin_username="admin",
                admin_password="ChangeMe-Now-123!",
            ))
        valid = Settings(
            environment="production",
            secret_key="random-production-secret-value-longer-than-thirty-two-characters",
            admin_username="portfolio-owner",
            admin_password="a-unique-production-password-2026",
        )
        validate_production_configuration(valid)


if __name__ == "__main__":
    unittest.main()
