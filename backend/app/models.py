from datetime import datetime, timezone
from sqlalchemy import Boolean, DateTime, Integer, String, Text, ForeignKey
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

class Skill(Base):
    __tablename__ = "skills"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(120), unique=True)
    level: Mapped[str] = mapped_column(String(80), default="Intermediate")
    tools: Mapped[str] = mapped_column(Text, default="")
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

class PortfolioGalleryImage(Base):
    __tablename__ = "portfolio_gallery_images"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    portfolio_id: Mapped[int] = mapped_column(ForeignKey("portfolios.id", ondelete="CASCADE"), index=True)
    image_url: Mapped[str] = mapped_column(String(500))
    alt_text: Mapped[str] = mapped_column(String(255), default="")
    sort_order: Mapped[int] = mapped_column(Integer, default=0)
    portfolio: Mapped[Portfolio] = relationship(back_populates="gallery_images")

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
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc, onupdate=now_utc)
    gallery_images: Mapped[list["ProjectGalleryImage"]] = relationship(
        back_populates="project", cascade="all, delete-orphan", order_by="ProjectGalleryImage.sort_order"
    )
    portfolio: Mapped[Portfolio | None] = relationship(back_populates="projects")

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
