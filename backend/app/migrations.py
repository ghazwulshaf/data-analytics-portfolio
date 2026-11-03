import json

from sqlalchemy import inspect, text
from sqlalchemy.orm import Session

from .models import PageContent, PageTranslation, Portfolio, PortfolioTranslation, Project, ProjectTranslation, ProfileTranslation, SiteProfile

PROJECT_COLUMNS = {
    "industry": "VARCHAR(120)",
    "start_date": "DATE",
    "completion_date": "DATE",
    "duration": "VARCHAR(120)",
    "publication_date": "DATETIME",
    "seo_title": "VARCHAR(180)",
    "seo_description": "TEXT",
    "business_background": "TEXT",
    "dataset_info": "JSON",
    "data_preparation": "JSON",
    "exploratory_analysis": "JSON",
    "methodology": "JSON",
    "objectives": "JSON",
    "research_questions": "JSON",
    "expected_outcomes": "JSON",
    "findings": "JSON",
    "recommendations": "JSON",
    "outcomes": "JSON",
    "visualizations": "JSON",
    "references": "JSON",
}

CATALOG_TABLES = {
    "portfolio_categories": """
        CREATE TABLE IF NOT EXISTS portfolio_categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            slug VARCHAR(180) NOT NULL UNIQUE,
            name VARCHAR(180) NOT NULL,
            short_description TEXT NOT NULL DEFAULT '',
            full_description TEXT NOT NULL DEFAULT '',
            icon VARCHAR(255) NOT NULL DEFAULT '',
            cover_image VARCHAR(500) NOT NULL DEFAULT '',
            display_order INTEGER NOT NULL DEFAULT 0,
            featured BOOLEAN NOT NULL DEFAULT 0,
            is_published BOOLEAN NOT NULL DEFAULT 1,
            seo_title VARCHAR(180) NOT NULL DEFAULT '',
            seo_description TEXT NOT NULL DEFAULT '',
            created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
        )
    """,
    "portfolio_specializations": """
        CREATE TABLE IF NOT EXISTS portfolio_specializations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category_id INTEGER NOT NULL,
            name VARCHAR(180) NOT NULL,
            slug VARCHAR(180) NOT NULL,
            short_description TEXT NOT NULL DEFAULT '',
            full_description TEXT NOT NULL DEFAULT '',
            icon VARCHAR(255) NOT NULL DEFAULT '',
            display_order INTEGER NOT NULL DEFAULT 0,
            is_published BOOLEAN NOT NULL DEFAULT 1,
            created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(category_id, slug),
            FOREIGN KEY(category_id) REFERENCES portfolio_categories(id) ON DELETE CASCADE
        )
    """,
    "technologies": """
        CREATE TABLE IF NOT EXISTS technologies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name VARCHAR(180) NOT NULL UNIQUE,
            slug VARCHAR(180) NOT NULL UNIQUE,
            description TEXT NOT NULL DEFAULT '',
            icon VARCHAR(255) NOT NULL DEFAULT '',
            display_order INTEGER NOT NULL DEFAULT 0,
            is_published BOOLEAN NOT NULL DEFAULT 1,
            created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
        )
    """,
    "project_types": """
        CREATE TABLE IF NOT EXISTS project_types (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name VARCHAR(180) NOT NULL UNIQUE,
            slug VARCHAR(180) NOT NULL UNIQUE,
            description TEXT NOT NULL DEFAULT '',
            display_order INTEGER NOT NULL DEFAULT 0,
            is_published BOOLEAN NOT NULL DEFAULT 1,
            created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
        )
    """,
    "methodologies": """
        CREATE TABLE IF NOT EXISTS methodologies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name VARCHAR(180) NOT NULL UNIQUE,
            slug VARCHAR(180) NOT NULL UNIQUE,
            description TEXT NOT NULL DEFAULT '',
            display_order INTEGER NOT NULL DEFAULT 0,
            is_published BOOLEAN NOT NULL DEFAULT 1,
            created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
        )
    """,
    "project_categories": """
        CREATE TABLE IF NOT EXISTS project_categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            project_id INTEGER NOT NULL,
            category_id INTEGER NOT NULL,
            UNIQUE(project_id, category_id),
            FOREIGN KEY(project_id) REFERENCES projects(id) ON DELETE CASCADE,
            FOREIGN KEY(category_id) REFERENCES portfolio_categories(id) ON DELETE CASCADE
        )
    """,
    "project_specializations": """
        CREATE TABLE IF NOT EXISTS project_specializations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            project_id INTEGER NOT NULL,
            specialization_id INTEGER NOT NULL,
            UNIQUE(project_id, specialization_id),
            FOREIGN KEY(project_id) REFERENCES projects(id) ON DELETE CASCADE,
            FOREIGN KEY(specialization_id) REFERENCES portfolio_specializations(id) ON DELETE CASCADE
        )
    """,
    "project_technologies": """
        CREATE TABLE IF NOT EXISTS project_technologies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            project_id INTEGER NOT NULL,
            technology_id INTEGER NOT NULL,
            UNIQUE(project_id, technology_id),
            FOREIGN KEY(project_id) REFERENCES projects(id) ON DELETE CASCADE,
            FOREIGN KEY(technology_id) REFERENCES technologies(id) ON DELETE CASCADE
        )
    """,
    "project_skills": """
        CREATE TABLE IF NOT EXISTS project_skills (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            project_id INTEGER NOT NULL,
            skill_id INTEGER NOT NULL,
            UNIQUE(project_id, skill_id),
            FOREIGN KEY(project_id) REFERENCES projects(id) ON DELETE CASCADE,
            FOREIGN KEY(skill_id) REFERENCES skills(id) ON DELETE CASCADE
        )
    """,
    "project_methodologies": """
        CREATE TABLE IF NOT EXISTS project_methodologies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            project_id INTEGER NOT NULL,
            methodology_id INTEGER NOT NULL,
            UNIQUE(project_id, methodology_id),
            FOREIGN KEY(project_id) REFERENCES projects(id) ON DELETE CASCADE,
            FOREIGN KEY(methodology_id) REFERENCES methodologies(id) ON DELETE CASCADE
        )
    """,
    "project_sections": """
        CREATE TABLE IF NOT EXISTS project_sections (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            project_id INTEGER NOT NULL,
            title VARCHAR(180) NOT NULL DEFAULT '',
            slug VARCHAR(180) NOT NULL DEFAULT '',
            description TEXT NOT NULL DEFAULT '',
            section_type VARCHAR(80) NOT NULL DEFAULT 'custom',
            template_name VARCHAR(80) NOT NULL DEFAULT 'custom',
            display_order INTEGER NOT NULL DEFAULT 0,
            is_visible BOOLEAN NOT NULL DEFAULT 1,
            is_published BOOLEAN NOT NULL DEFAULT 1,
            layout VARCHAR(80) NOT NULL DEFAULT 'default',
            created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(project_id) REFERENCES projects(id) ON DELETE CASCADE
        )
    """,
    "project_content_blocks": """
        CREATE TABLE IF NOT EXISTS project_content_blocks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            section_id INTEGER NOT NULL,
            block_type VARCHAR(80) NOT NULL DEFAULT 'rich_text',
            title VARCHAR(180) NOT NULL DEFAULT '',
            identifier VARCHAR(180) NOT NULL DEFAULT '',
            content TEXT NOT NULL DEFAULT '',
            config_json JSON,
            display_order INTEGER NOT NULL DEFAULT 0,
            is_visible BOOLEAN NOT NULL DEFAULT 1,
            created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(section_id) REFERENCES project_sections(id) ON DELETE CASCADE
        )
    """,
    "project_resources": """
        CREATE TABLE IF NOT EXISTS project_resources (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            project_id INTEGER NOT NULL,
            label VARCHAR(180) NOT NULL DEFAULT '',
            url VARCHAR(1000) NOT NULL DEFAULT '',
            resource_type VARCHAR(80) NOT NULL DEFAULT 'external',
            description TEXT NOT NULL DEFAULT '',
            sort_order INTEGER NOT NULL DEFAULT 0,
            is_published BOOLEAN NOT NULL DEFAULT 1,
            created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(project_id) REFERENCES projects(id) ON DELETE CASCADE
        )
    """,
    "media_assets": """
        CREATE TABLE IF NOT EXISTS media_assets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            project_id INTEGER,
            asset_type VARCHAR(80) NOT NULL DEFAULT 'image',
            file_url VARCHAR(1000) NOT NULL DEFAULT '',
            alt_text VARCHAR(255) NOT NULL DEFAULT '',
            caption TEXT NOT NULL DEFAULT '',
            mime_type VARCHAR(120) NOT NULL DEFAULT '',
            file_size INTEGER,
            sort_order INTEGER NOT NULL DEFAULT 0,
            is_published BOOLEAN NOT NULL DEFAULT 1,
            created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(project_id) REFERENCES projects(id) ON DELETE SET NULL
        )
    """,
}


def upgrade_additive_schema(engine) -> None:
    inspector = inspect(engine)
    table_names = set(inspector.get_table_names())
    if "projects" not in table_names:
        return
    columns = {column["name"] for column in inspector.get_columns("projects")}
    with engine.begin() as connection:
        for name, column_type in PROJECT_COLUMNS.items():
            if name not in columns:
                connection.execute(text(f'ALTER TABLE projects ADD COLUMN "{name}" {column_type}'))
        for table_name, ddl in CATALOG_TABLES.items():
            if table_name not in table_names:
                connection.execute(text(ddl))


def _project_content(item) -> dict:
    return {
        "title": item.title,
        "summary": item.summary,
        "overview": item.detail_html,
        "business_background": item.business_background or "",
        "problem_statement": item.problem,
        "objectives": item.objectives or [],
        "research_questions": item.research_questions or [],
        "expected_outcomes": item.expected_outcomes or [],
        "dataset_info": item.dataset_info or {},
        "data_preparation": item.data_preparation or {},
        "exploratory_analysis": item.exploratory_analysis or {},
        "methodology": item.methodology or {},
        "findings": item.findings or [],
        "recommendations": item.recommendations or [],
        "outcomes": item.outcomes or {"conclusion": item.outcome},
        "visualizations": item.visualizations or [],
        "references": item.references or [],
        "seo_title": item.seo_title or "",
        "seo_description": item.seo_description or "",
    }


def backfill_indonesian_translations(db: Session) -> None:
    def add(row_model, owner_field: str, owner_id: int, content: dict) -> None:
        exists = db.query(row_model.id).filter(
            getattr(row_model, owner_field) == owner_id,
            row_model.language_code == "id",
        ).first()
        if not exists:
            db.add(row_model(
                **{owner_field: owner_id},
                language_code="id",
                content=json.loads(json.dumps(content, ensure_ascii=False)),
            ))

    profile = db.query(SiteProfile).first()
    if profile:
        add(ProfileTranslation, "profile_id", profile.id, {
            "name": profile.name,
            "role": profile.role,
            "location": profile.location,
            "intro": profile.intro,
            "about": profile.about,
        })
    for page in db.query(PageContent).all():
        add(PageTranslation, "page_id", page.id, {"title": page.title, "subtitle": page.subtitle, "body": page.body})
    for project in db.query(Project).all():
        add(ProjectTranslation, "project_id", project.id, _project_content(project))
    for portfolio in db.query(Portfolio).all():
        add(PortfolioTranslation, "portfolio_id", portfolio.id, {
            "title": portfolio.title,
            "summary": portfolio.summary,
            "overview": portfolio.detail_html,
            "business_background": "",
            "problem_statement": portfolio.problem,
            "objectives": [],
            "research_questions": [],
            "expected_outcomes": [],
            "dataset_info": {},
            "data_preparation": {},
            "exploratory_analysis": {},
            "methodology": {},
            "findings": [],
            "recommendations": [],
            "outcomes": {"conclusion": portfolio.outcome},
            "visualizations": [],
            "references": [],
            "seo_title": "",
            "seo_description": "",
        })
    db.commit()
