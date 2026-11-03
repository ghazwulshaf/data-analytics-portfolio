from datetime import date, datetime, timezone
from sqlalchemy import Boolean, Date, DateTime, Index, Integer, JSON, String, Text, ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from .database import Base

def now_utc():
    return datetime.now(timezone.utc)

class AdminUser(Base):
    __tablename__ = "admin_users"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    username: Mapped[str] = mapped_column(String(80), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)

class SiteProfile(Base):
    __tablename__ = "site_profile"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, default=1)
    name: Mapped[str] = mapped_column(String(120), default="Nama Anda")
    role: Mapped[str] = mapped_column(String(120), default="Data Analyst")
    location: Mapped[str] = mapped_column(String(120), default="Indonesia")
    email: Mapped[str] = mapped_column(String(255), default="hello@example.com")
    intro: Mapped[str] = mapped_column(Text, default="Mengubah data yang kompleks menjadi insight yang jelas, visual, dan dapat ditindaklanjuti.")
    about: Mapped[str] = mapped_column(Text, default="Saya adalah data analyst yang tertarik pada proses mengolah data mentah menjadi informasi yang membantu pengambilan keputusan.")
    linkedin_url: Mapped[str] = mapped_column(String(500), default="https://www.linkedin.com/")
    github_url: Mapped[str] = mapped_column(String(500), default="https://github.com/")
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc, onupdate=now_utc)
    translations: Mapped[list["ProfileTranslation"]] = relationship(back_populates="profile", cascade="all, delete-orphan")

class Skill(Base):
    __tablename__ = "skills"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(120), unique=True)
    level: Mapped[str] = mapped_column(String(80), default="Intermediate")
    tools: Mapped[str] = mapped_column(Text, default="")
    kind: Mapped[str] = mapped_column(String(20), default="capability")
    sort_order: Mapped[int] = mapped_column(Integer, default=0)
    is_visible: Mapped[bool] = mapped_column(Boolean, default=True)

class Experience(Base):
    __tablename__ = "experiences"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    kind: Mapped[str] = mapped_column(String(20), default="work", index=True)
    title: Mapped[str] = mapped_column(String(180))
    organization: Mapped[str] = mapped_column(String(180))
    location: Mapped[str] = mapped_column(String(180), default="")
    start_date: Mapped[str] = mapped_column(String(30), default="")
    end_date: Mapped[str] = mapped_column(String(30), default="")
    description: Mapped[str] = mapped_column(Text, default="")
    sort_order: Mapped[int] = mapped_column(Integer, default=0)
    is_visible: Mapped[bool] = mapped_column(Boolean, default=True)

class Portfolio(Base):
    __tablename__ = "portfolios"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    slug: Mapped[str] = mapped_column(String(180), unique=True, index=True)
    title: Mapped[str] = mapped_column(String(180))
    category: Mapped[str] = mapped_column(String(80), default="Data Analysis")
    year: Mapped[str] = mapped_column(String(10), default="2026")
    project_type: Mapped[str] = mapped_column(String(120), default="Business Intelligence")
    summary: Mapped[str] = mapped_column(Text, default="")
    detail_html: Mapped[str] = mapped_column(Text, default="")
    problem: Mapped[str] = mapped_column(Text, default="")
    approach_json: Mapped[str] = mapped_column(Text, default="[]")
    outcome: Mapped[str] = mapped_column(Text, default="")
    tools_json: Mapped[str] = mapped_column(Text, default="[]")
    metric: Mapped[str] = mapped_column(String(255), default="")
    tone: Mapped[str] = mapped_column(String(30), default="green")
    cover_image: Mapped[str] = mapped_column(String(500), default="")
    featured: Mapped[bool] = mapped_column(Boolean, default=False)
    is_published: Mapped[bool] = mapped_column(Boolean, default=True)
    sort_order: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc, onupdate=now_utc)
    gallery_images: Mapped[list["PortfolioGalleryImage"]] = relationship(
        back_populates="portfolio", cascade="all, delete-orphan", order_by="PortfolioGalleryImage.sort_order"
    )
    projects: Mapped[list["Project"]] = relationship(back_populates="portfolio")
    translations: Mapped[list["PortfolioTranslation"]] = relationship(back_populates="portfolio", cascade="all, delete-orphan")

class PortfolioGalleryImage(Base):
    __tablename__ = "portfolio_gallery_images"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    portfolio_id: Mapped[int] = mapped_column(ForeignKey("portfolios.id", ondelete="CASCADE"), index=True)
    image_url: Mapped[str] = mapped_column(String(500))
    alt_text: Mapped[str] = mapped_column(String(255), default="")
    sort_order: Mapped[int] = mapped_column(Integer, default=0)
    portfolio: Mapped[Portfolio] = relationship(back_populates="gallery_images")

class PortfolioCategory(Base):
    __tablename__ = "portfolio_categories"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    slug: Mapped[str] = mapped_column(String(180), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(180))
    short_description: Mapped[str] = mapped_column(Text, default="")
    full_description: Mapped[str] = mapped_column(Text, default="")
    icon: Mapped[str] = mapped_column(String(255), default="")
    cover_image: Mapped[str] = mapped_column(String(500), default="")
    display_order: Mapped[int] = mapped_column(Integer, default=0)
    featured: Mapped[bool] = mapped_column(Boolean, default=False)
    is_published: Mapped[bool] = mapped_column(Boolean, default=True)
    seo_title: Mapped[str] = mapped_column(String(180), default="")
    seo_description: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc, onupdate=now_utc)
    specializations: Mapped[list["PortfolioSpecialization"]] = relationship(back_populates="category", cascade="all, delete-orphan")
    project_links: Mapped[list["ProjectCategory"]] = relationship(back_populates="category", cascade="all, delete-orphan")

class PortfolioSpecialization(Base):
    __tablename__ = "portfolio_specializations"
    __table_args__ = (UniqueConstraint("category_id", "slug", name="uq_specialization_category_slug"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    category_id: Mapped[int] = mapped_column(ForeignKey("portfolio_categories.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(180))
    slug: Mapped[str] = mapped_column(String(180))
    short_description: Mapped[str] = mapped_column(Text, default="")
    full_description: Mapped[str] = mapped_column(Text, default="")
    icon: Mapped[str] = mapped_column(String(255), default="")
    display_order: Mapped[int] = mapped_column(Integer, default=0)
    is_published: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc, onupdate=now_utc)
    category: Mapped[PortfolioCategory] = relationship(back_populates="specializations")
    project_links: Mapped[list["ProjectSpecialization"]] = relationship(back_populates="specialization", cascade="all, delete-orphan")

class Technology(Base):
    __tablename__ = "technologies"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(180), unique=True, index=True)
    slug: Mapped[str] = mapped_column(String(180), unique=True, index=True)
    description: Mapped[str] = mapped_column(Text, default="")
    icon: Mapped[str] = mapped_column(String(255), default="")
    display_order: Mapped[int] = mapped_column(Integer, default=0)
    is_published: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc, onupdate=now_utc)
    project_links: Mapped[list["ProjectTechnology"]] = relationship(back_populates="technology", cascade="all, delete-orphan")

class ProjectType(Base):
    __tablename__ = "project_types"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(180), unique=True, index=True)
    slug: Mapped[str] = mapped_column(String(180), unique=True, index=True)
    description: Mapped[str] = mapped_column(Text, default="")
    display_order: Mapped[int] = mapped_column(Integer, default=0)
    is_published: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc, onupdate=now_utc)

class Methodology(Base):
    __tablename__ = "methodologies"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(180), unique=True, index=True)
    slug: Mapped[str] = mapped_column(String(180), unique=True, index=True)
    description: Mapped[str] = mapped_column(Text, default="")
    display_order: Mapped[int] = mapped_column(Integer, default=0)
    is_published: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc, onupdate=now_utc)
    project_links: Mapped[list["ProjectMethodology"]] = relationship(back_populates="methodology", cascade="all, delete-orphan")

class Project(Base):
    __tablename__ = "projects"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    slug: Mapped[str] = mapped_column(String(180), unique=True, index=True)
    title: Mapped[str] = mapped_column(String(180))
    category: Mapped[str] = mapped_column(String(80), default="Data Analysis")
    year: Mapped[str] = mapped_column(String(10), default="2026")
    project_type: Mapped[str] = mapped_column(String(120), default="Business Intelligence")
    summary: Mapped[str] = mapped_column(Text, default="")
    detail_html: Mapped[str] = mapped_column(Text, default="")
    portfolio_id: Mapped[int | None] = mapped_column(ForeignKey("portfolios.id", ondelete="SET NULL"), nullable=True, index=True)
    problem: Mapped[str] = mapped_column(Text, default="")
    approach_json: Mapped[str] = mapped_column(Text, default="[]")
    outcome: Mapped[str] = mapped_column(Text, default="")
    tools_json: Mapped[str] = mapped_column(Text, default="[]")
    metric: Mapped[str] = mapped_column(String(255), default="")
    tone: Mapped[str] = mapped_column(String(30), default="green")
    cover_image: Mapped[str] = mapped_column(String(500), default="")
    featured: Mapped[bool] = mapped_column(Boolean, default=False)
    is_published: Mapped[bool] = mapped_column(Boolean, default=True)
    sort_order: Mapped[int] = mapped_column(Integer, default=0)
    industry: Mapped[str | None] = mapped_column(String(120), nullable=True)
    start_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    completion_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    duration: Mapped[str | None] = mapped_column(String(120), nullable=True)
    publication_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    seo_title: Mapped[str | None] = mapped_column(String(180), nullable=True)
    seo_description: Mapped[str | None] = mapped_column(Text, nullable=True)
    business_background: Mapped[str | None] = mapped_column(Text, nullable=True)
    dataset_info: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    data_preparation: Mapped[list | None] = mapped_column(JSON, nullable=True)
    exploratory_analysis: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    methodology: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    objectives: Mapped[list | None] = mapped_column(JSON, nullable=True)
    research_questions: Mapped[list | None] = mapped_column(JSON, nullable=True)
    expected_outcomes: Mapped[list | None] = mapped_column(JSON, nullable=True)
    findings: Mapped[list | None] = mapped_column(JSON, nullable=True)
    recommendations: Mapped[list | None] = mapped_column(JSON, nullable=True)
    outcomes: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    visualizations: Mapped[list | None] = mapped_column(JSON, nullable=True)
    references: Mapped[list | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc, onupdate=now_utc)
    gallery_images: Mapped[list["ProjectGalleryImage"]] = relationship(
        back_populates="project", cascade="all, delete-orphan", order_by="ProjectGalleryImage.sort_order"
    )
    portfolio: Mapped[Portfolio | None] = relationship(back_populates="projects")
    translations: Mapped[list["ProjectTranslation"]] = relationship(back_populates="project", cascade="all, delete-orphan")
    category_links: Mapped[list["ProjectCategory"]] = relationship(back_populates="project", cascade="all, delete-orphan")
    specialization_links: Mapped[list["ProjectSpecialization"]] = relationship(back_populates="project", cascade="all, delete-orphan")
    technology_links: Mapped[list["ProjectTechnology"]] = relationship(back_populates="project", cascade="all, delete-orphan")
    skill_links: Mapped[list["ProjectSkill"]] = relationship(back_populates="project", cascade="all, delete-orphan")
    methodology_links: Mapped[list["ProjectMethodology"]] = relationship(back_populates="project", cascade="all, delete-orphan")
    sections: Mapped[list["ProjectSection"]] = relationship(back_populates="project", cascade="all, delete-orphan")
    resources: Mapped[list["ProjectResource"]] = relationship(back_populates="project", cascade="all, delete-orphan")
    media_assets: Mapped[list["MediaAsset"]] = relationship(back_populates="project", cascade="all, delete-orphan")

class ProjectCategory(Base):
    __tablename__ = "project_categories"
    __table_args__ = (UniqueConstraint("project_id", "category_id", name="uq_project_category"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), index=True)
    category_id: Mapped[int] = mapped_column(ForeignKey("portfolio_categories.id", ondelete="CASCADE"), index=True)
    project: Mapped[Project] = relationship(back_populates="category_links")
    category: Mapped[PortfolioCategory] = relationship(back_populates="project_links")

class ProjectSpecialization(Base):
    __tablename__ = "project_specializations"
    __table_args__ = (UniqueConstraint("project_id", "specialization_id", name="uq_project_specialization"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), index=True)
    specialization_id: Mapped[int] = mapped_column(ForeignKey("portfolio_specializations.id", ondelete="CASCADE"), index=True)
    project: Mapped[Project] = relationship(back_populates="specialization_links")
    specialization: Mapped[PortfolioSpecialization] = relationship(back_populates="project_links")

class ProjectTechnology(Base):
    __tablename__ = "project_technologies"
    __table_args__ = (UniqueConstraint("project_id", "technology_id", name="uq_project_technology"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), index=True)
    technology_id: Mapped[int] = mapped_column(ForeignKey("technologies.id", ondelete="CASCADE"), index=True)
    project: Mapped[Project] = relationship(back_populates="technology_links")
    technology: Mapped[Technology] = relationship(back_populates="project_links")

class ProjectSkill(Base):
    __tablename__ = "project_skills"
    __table_args__ = (UniqueConstraint("project_id", "skill_id", name="uq_project_skill"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), index=True)
    skill_id: Mapped[int] = mapped_column(ForeignKey("skills.id", ondelete="CASCADE"), index=True)
    project: Mapped[Project] = relationship(back_populates="skill_links")
    skill: Mapped[Skill] = relationship() 

class ProjectMethodology(Base):
    __tablename__ = "project_methodologies"
    __table_args__ = (UniqueConstraint("project_id", "methodology_id", name="uq_project_methodology"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), index=True)
    methodology_id: Mapped[int] = mapped_column(ForeignKey("methodologies.id", ondelete="CASCADE"), index=True)
    project: Mapped[Project] = relationship(back_populates="methodology_links")
    methodology: Mapped[Methodology] = relationship(back_populates="project_links")

class ProjectSection(Base):
    __tablename__ = "project_sections"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), index=True)
    title: Mapped[str] = mapped_column(String(180), default="")
    slug: Mapped[str] = mapped_column(String(180), default="")
    description: Mapped[str] = mapped_column(Text, default="")
    section_type: Mapped[str] = mapped_column(String(80), default="custom")
    template_name: Mapped[str] = mapped_column(String(80), default="custom")
    display_order: Mapped[int] = mapped_column(Integer, default=0)
    is_visible: Mapped[bool] = mapped_column(Boolean, default=True)
    is_published: Mapped[bool] = mapped_column(Boolean, default=True)
    layout: Mapped[str] = mapped_column(String(80), default="default")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc, onupdate=now_utc)
    project: Mapped[Project] = relationship(back_populates="sections")
    blocks: Mapped[list["ProjectContentBlock"]] = relationship(back_populates="section", cascade="all, delete-orphan")

class ProjectContentBlock(Base):
    __tablename__ = "project_content_blocks"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    section_id: Mapped[int] = mapped_column(ForeignKey("project_sections.id", ondelete="CASCADE"), index=True)
    block_type: Mapped[str] = mapped_column(String(80), default="rich_text")
    title: Mapped[str] = mapped_column(String(180), default="")
    identifier: Mapped[str] = mapped_column(String(180), default="")
    content: Mapped[str] = mapped_column(Text, default="")
    config_json: Mapped[dict | None] = mapped_column(JSON, default=dict, nullable=True)
    display_order: Mapped[int] = mapped_column(Integer, default=0)
    is_visible: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc, onupdate=now_utc)
    section: Mapped[ProjectSection] = relationship(back_populates="blocks")

class ProjectResource(Base):
    __tablename__ = "project_resources"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), index=True)
    label: Mapped[str] = mapped_column(String(180), default="")
    url: Mapped[str] = mapped_column(String(1000), default="")
    resource_type: Mapped[str] = mapped_column(String(80), default="external")
    description: Mapped[str] = mapped_column(Text, default="")
    sort_order: Mapped[int] = mapped_column(Integer, default=0)
    is_published: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc, onupdate=now_utc)
    project: Mapped[Project] = relationship(back_populates="resources")

class MediaAsset(Base):
    __tablename__ = "media_assets"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    project_id: Mapped[int | None] = mapped_column(ForeignKey("projects.id", ondelete="SET NULL"), nullable=True, index=True)
    asset_type: Mapped[str] = mapped_column(String(80), default="image")
    file_url: Mapped[str] = mapped_column(String(1000), default="")
    alt_text: Mapped[str] = mapped_column(String(255), default="")
    caption: Mapped[str] = mapped_column(Text, default="")
    mime_type: Mapped[str] = mapped_column(String(120), default="")
    file_size: Mapped[int | None] = mapped_column(Integer, nullable=True)
    sort_order: Mapped[int] = mapped_column(Integer, default=0)
    is_published: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc, onupdate=now_utc)
    project: Mapped[Project | None] = relationship(back_populates="media_assets")

class TranslationFields:
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    language_code: Mapped[str] = mapped_column(String(2), nullable=False, index=True)
    content: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc, onupdate=now_utc)

class ProfileTranslation(TranslationFields, Base):
    __tablename__ = "profile_translations"
    __table_args__ = (UniqueConstraint("profile_id", "language_code", name="uq_profile_translation_language"),)
    profile_id: Mapped[int] = mapped_column(ForeignKey("site_profile.id", ondelete="CASCADE"), index=True)
    profile: Mapped[SiteProfile] = relationship(back_populates="translations")

class PageTranslation(TranslationFields, Base):
    __tablename__ = "page_translations"
    __table_args__ = (UniqueConstraint("page_id", "language_code", name="uq_page_translation_language"),)
    page_id: Mapped[int] = mapped_column(ForeignKey("page_content.id", ondelete="CASCADE"), index=True)
    page: Mapped["PageContent"] = relationship(back_populates="translations")

class ProjectTranslation(TranslationFields, Base):
    __tablename__ = "project_translations"
    __table_args__ = (UniqueConstraint("project_id", "language_code", name="uq_project_translation_language"),)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), index=True)
    project: Mapped[Project] = relationship(back_populates="translations")

class PortfolioTranslation(TranslationFields, Base):
    __tablename__ = "portfolio_translations"
    __table_args__ = (UniqueConstraint("portfolio_id", "language_code", name="uq_portfolio_translation_language"),)
    portfolio_id: Mapped[int] = mapped_column(ForeignKey("portfolios.id", ondelete="CASCADE"), index=True)
    portfolio: Mapped[Portfolio] = relationship(back_populates="translations")

class ProjectGalleryImage(Base):
    __tablename__ = "project_gallery_images"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), index=True)
    image_url: Mapped[str] = mapped_column(String(500))
    alt_text: Mapped[str] = mapped_column(String(255), default="")
    sort_order: Mapped[int] = mapped_column(Integer, default=0)
    project: Mapped[Project] = relationship(back_populates="gallery_images")

class PageContent(Base):
    __tablename__ = "page_content"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    slug: Mapped[str] = mapped_column(String(60), unique=True, index=True)
    title: Mapped[str] = mapped_column(String(180), default="")
    subtitle: Mapped[str] = mapped_column(Text, default="")
    body: Mapped[str] = mapped_column(Text, default="")
    is_visible: Mapped[bool] = mapped_column(Boolean, default=True)
    translations: Mapped[list[PageTranslation]] = relationship(back_populates="page", cascade="all, delete-orphan")

class SiteSetting(Base):
    __tablename__ = "site_settings"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    key: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    value: Mapped[str] = mapped_column(Text, default="")

class ContactMessage(Base):
    __tablename__ = "contact_messages"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(120))
    email: Mapped[str] = mapped_column(String(255))
    subject: Mapped[str] = mapped_column(String(200), default="")
    message: Mapped[str] = mapped_column(Text)
    is_read: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)
