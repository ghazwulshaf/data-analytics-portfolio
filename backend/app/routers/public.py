import json
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.orm import Session
from ..database import get_db
from ..models import (
    PageTranslation, ProfileTranslation, ProjectTranslation, PortfolioTranslation,
    SiteProfile, Skill, Experience, Portfolio, PortfolioCategory, PortfolioSpecialization,
    Technology, Methodology, Project, ProjectType, ProjectCategory, ProjectSpecialization,
    ProjectTechnology, ProjectMethodology, ProjectSection, ProjectContentBlock,
    ProjectResource, PageContent, SiteSetting, ContactMessage
)
from ..schemas import ContactInput
from ..rate_limit import rate_limiter

router = APIRouter(prefix="/api/public", tags=["Public website"])

def localized_content(db: Session, entity_type: str, entity_id: int, language: str, base: dict):
    translations = {
        "profile": (ProfileTranslation, "profile_id"),
        "page": (PageTranslation, "page_id"),
        "project": (ProjectTranslation, "project_id"),
        "portfolio": (PortfolioTranslation, "portfolio_id"),
    }
    row_model, owner_field = translations[entity_type]
    rows = {
        row.language_code: row.content
        for row in db.query(row_model).filter(
            getattr(row_model, owner_field) == entity_id,
            row_model.language_code.in_(("id", "en")),
        ).all()
    }
    used_language = language if language in rows else ("id" if "id" in rows else ("en" if "en" in rows else None))
    content = dict(base)
    for key, value in (rows.get(used_language, {}) if used_language else {}).items():
        if value is None or value == "" or value == [] or value == {}:
            if base.get(key) not in (None, "", [], {}):
                continue
        content[key] = value
    required = ("title", "summary") if entity_type in ("project", "portfolio") else (
        ("name", "intro", "about") if entity_type == "profile" else ("title", "subtitle", "body")
    )
    requested_content = rows.get(language, {})
    missing = [key for key in required if not str(requested_content.get(key, "")).strip()]
    content["translation_status"] = {
        "requested": language,
        "available": sorted(rows),
        "used": used_language,
        "is_fallback": used_language != language or bool(missing),
        "is_complete": not missing and language in rows,
        "missing_fields": missing,
    }
    return content

def project_dict(p, db: Session, language: str):
    legacy = {"title":p.title,"summary":p.summary,"overview":p.detail_html,"business_background":p.business_background or "",
        "problem_statement":p.problem,"objectives":p.objectives or [],"research_questions":p.research_questions or [],
        "expected_outcomes":p.expected_outcomes or [],"dataset_info":p.dataset_info or {},
        "data_preparation":p.data_preparation or {},"exploratory_analysis":p.exploratory_analysis or {},
        "methodology":p.methodology or {},"findings":p.findings or [],"recommendations":p.recommendations or [],
        "outcomes":p.outcomes or {"conclusion":p.outcome},"visualizations":p.visualizations or [],
        "references":p.references or [],"seo_title":p.seo_title or "","seo_description":p.seo_description or ""}
    translated = localized_content(db, "project", p.id, language, legacy)
    return {"id":p.id,"slug":p.slug,"title":translated["title"],"category":p.category,"year":p.year,"type":p.project_type,"project_type":p.project_type,"summary":translated["summary"],"detail_html":translated.get("overview",p.detail_html),"overview":translated.get("overview",p.detail_html),"portfolio_id":p.portfolio_id,"gallery_images":[{"image_url":image.image_url,"alt_text":image.alt_text,"sort_order":image.sort_order} for image in p.gallery_images],"problem":translated.get("problem_statement",p.problem),"problem_statement":translated.get("problem_statement",p.problem),"business_background":translated.get("business_background",p.business_background or ""),"approach":json.loads(p.approach_json or "[]"),"outcome":translated.get("outcomes",{}).get("conclusion",p.outcome),"tools":json.loads(p.tools_json or "[]"),"metric":p.metric,"tone":p.tone,"cover_image":p.cover_image,"featured":p.featured,"sort_order":p.sort_order,"industry":p.industry,"start_date":p.start_date,"completion_date":p.completion_date,"duration":p.duration,"publication_date":p.publication_date,"dataset_info":translated.get("dataset_info",{}),"data_preparation":translated.get("data_preparation",{}),"exploratory_analysis":translated.get("exploratory_analysis",{}),"methodology":translated.get("methodology",{}),"objectives":translated.get("objectives",[]),"research_questions":translated.get("research_questions",[]),"expected_outcomes":translated.get("expected_outcomes",[]),"findings":translated.get("findings",[]),"recommendations":translated.get("recommendations",[]),"outcomes":translated.get("outcomes",{}),"visualizations":translated.get("visualizations",[]),"references":translated.get("references",[]),"seo_title":translated.get("seo_title",p.seo_title or ""),"seo_description":translated.get("seo_description",p.seo_description or ""),"categories":[{"id":link.category_id,"slug":link.category.slug,"name":link.category.name} for link in p.category_links if link.category.is_published],"specializations":[{"id":link.specialization_id,"slug":link.specialization.slug,"name":link.specialization.name} for link in p.specialization_links if link.specialization.is_published],"technologies":[{"id":link.technology_id,"slug":link.technology.slug,"name":link.technology.name} for link in p.technology_links if link.technology.is_published],"skills":[{"id":link.skill_id,"name":link.skill.name,"level":link.skill.level,"tools":link.skill.tools} for link in p.skill_links],"methodologies":[{"id":link.methodology_id,"slug":link.methodology.slug,"name":link.methodology.name} for link in p.methodology_links if link.methodology.is_published],"sections":[{"id":section.id,"title":section.title,"slug":section.slug,"description":section.description,"section_type":section.section_type,"layout":section.layout,"display_order":section.display_order,"blocks":[{"id":block.id,"block_type":block.block_type,"title":block.title,"identifier":block.identifier,"content":block.content,"config_json":block.config_json,"display_order":block.display_order} for block in db.query(ProjectContentBlock).filter(ProjectContentBlock.section_id == section.id, ProjectContentBlock.is_visible.is_(True)).order_by(ProjectContentBlock.display_order, ProjectContentBlock.id).all()]} for section in db.query(ProjectSection).filter(ProjectSection.project_id == p.id, ProjectSection.is_visible.is_(True), ProjectSection.is_published.is_(True)).order_by(ProjectSection.display_order, ProjectSection.id).all()],"resources":[{"id":resource.id,"label":resource.label,"url":resource.url,"resource_type":resource.resource_type,"description":resource.description,"sort_order":resource.sort_order} for resource in db.query(ProjectResource).filter(ProjectResource.project_id == p.id, ProjectResource.is_published.is_(True)).order_by(ProjectResource.sort_order, ProjectResource.id).all()],"translation_status":translated["translation_status"]}

def portfolio_dict(item, db: Session, language: str):
    translated = localized_content(db, "portfolio", item.id, language, {
        "title": item.title, "summary": item.summary, "overview": item.detail_html,
        "problem_statement": item.problem, "outcomes": {"conclusion": item.outcome},
    })
    return {"id":item.id,"slug":item.slug,"title":translated["title"],"category":item.category,"year":item.year,"type":item.project_type,"project_type":item.project_type,"summary":translated["summary"],"detail_html":translated.get("overview",item.detail_html),"overview":translated.get("overview",item.detail_html),"problem":translated.get("problem_statement",item.problem),"approach":json.loads(item.approach_json or "[]"),"outcome":translated.get("outcomes",{}).get("conclusion",item.outcome),"gallery_images":[{"image_url":image.image_url,"alt_text":image.alt_text,"sort_order":image.sort_order} for image in item.gallery_images],"tools":json.loads(item.tools_json or "[]"),"metric":item.metric,"tone":item.tone,"cover_image":item.cover_image,"featured":item.featured,"sort_order":item.sort_order,"translation_status":translated["translation_status"],"projects":[{"id":project.id,"slug":project.slug,"title":localized_content(db,"project",project.id,language,{"title":project.title,"summary":project.summary})["title"],"summary":localized_content(db,"project",project.id,language,{"title":project.title,"summary":project.summary})["summary"]} for project in item.projects if project.is_published]}

@router.get("/portfolio-categories")
def list_portfolio_categories(db: Session = Depends(get_db), lang: Literal["id", "en"] = Query("id")):
    items = db.query(PortfolioCategory).filter(PortfolioCategory.is_published.is_(True)).order_by(PortfolioCategory.display_order, PortfolioCategory.id).all()
    return [{
        "id": item.id,
        "slug": item.slug,
        "name": item.name,
        "short_description": item.short_description,
        "full_description": item.full_description,
        "icon": item.icon,
        "cover_image": item.cover_image,
        "display_order": item.display_order,
        "featured": item.featured,
        "seo_title": item.seo_title,
        "seo_description": item.seo_description,
        "specializations": [{
            "id": spec.id,
            "category_id": spec.category_id,
            "name": spec.name,
            "slug": spec.slug,
            "short_description": spec.short_description,
            "full_description": spec.full_description,
            "icon": spec.icon,
            "display_order": spec.display_order,
            "is_published": spec.is_published,
        } for spec in db.query(PortfolioSpecialization).filter(PortfolioSpecialization.category_id == item.id, PortfolioSpecialization.is_published.is_(True)).order_by(PortfolioSpecialization.display_order, PortfolioSpecialization.id).all()],
    } for item in items]

@router.get("/project-types")
def list_project_types(db: Session = Depends(get_db)):
    items = db.query(ProjectType).filter(ProjectType.is_published.is_(True)).order_by(ProjectType.display_order, ProjectType.id).all()
    return [{"id": item.id, "name": item.name, "slug": item.slug, "description": item.description} for item in items]

@router.get("/technologies")
def list_technologies(db: Session = Depends(get_db)):
    items = db.query(Technology).filter(Technology.is_published.is_(True)).order_by(Technology.display_order, Technology.id).all()
    return [{"id": item.id, "name": item.name, "slug": item.slug, "description": item.description, "icon": item.icon} for item in items]

@router.get("/methodologies")
def list_methodologies(db: Session = Depends(get_db)):
    items = db.query(Methodology).filter(Methodology.is_published.is_(True)).order_by(Methodology.display_order, Methodology.id).all()
    return [{"id": item.id, "name": item.name, "slug": item.slug, "description": item.description} for item in items]

@router.get("/portfolio-categories/{slug}")
def get_portfolio_category(slug: str, db: Session = Depends(get_db)):
    item = db.query(PortfolioCategory).filter(PortfolioCategory.slug == slug, PortfolioCategory.is_published.is_(True)).first()
    if not item:
        raise HTTPException(404, "Kategori portofolio tidak ditemukan.")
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
        "seo_title": item.seo_title,
        "seo_description": item.seo_description,
        "specializations": [{
            "id": spec.id,
            "category_id": spec.category_id,
            "name": spec.name,
            "slug": spec.slug,
            "short_description": spec.short_description,
            "full_description": spec.full_description,
            "icon": spec.icon,
            "display_order": spec.display_order,
        } for spec in db.query(PortfolioSpecialization).filter(
            PortfolioSpecialization.category_id == item.id,
            PortfolioSpecialization.is_published.is_(True),
        ).order_by(PortfolioSpecialization.display_order, PortfolioSpecialization.id).all()],
    }

@router.get("/projects")
def list_public_projects(db: Session = Depends(get_db), lang: Literal["id", "en"] = Query("id")):
    projects = db.query(Project).filter(Project.is_published.is_(True)).order_by(Project.sort_order, Project.id).all()
    return [project_dict(project, db, lang) for project in projects]

@router.get("/projects/{slug}")
def get_project_detail(slug: str, db: Session = Depends(get_db), lang: Literal["id", "en"] = Query("id")):
    item = db.query(Project).filter(Project.slug == slug, Project.is_published.is_(True)).first()
    if not item:
        raise HTTPException(404, "Proyek tidak ditemukan.")
    data = project_dict(item, db, lang)
    data["categories"] = [{
        "id": link.category_id,
        "slug": link.category.slug,
        "name": link.category.name,
    } for link in item.category_links if link.category.is_published]
    data["specializations"] = [{
        "id": link.specialization_id,
        "slug": link.specialization.slug,
        "name": link.specialization.name,
    } for link in item.specialization_links if link.specialization.is_published]
    data["technologies"] = [{
        "id": link.technology_id,
        "slug": link.technology.slug,
        "name": link.technology.name,
    } for link in item.technology_links if link.technology.is_published]
    data["skills"] = [{
        "id": link.skill_id,
        "name": link.skill.name,
        "level": link.skill.level,
        "tools": link.skill.tools,
    } for link in item.skill_links]
    data["methodologies"] = [{
        "id": link.methodology_id,
        "slug": link.methodology.slug,
        "name": link.methodology.name,
    } for link in item.methodology_links if link.methodology.is_published]
    data["sections"] = [{
        "id": section.id,
        "title": section.title,
        "slug": section.slug,
        "description": section.description,
        "section_type": section.section_type,
        "layout": section.layout,
        "display_order": section.display_order,
        "blocks": [{
            "id": block.id,
            "block_type": block.block_type,
            "title": block.title,
            "identifier": block.identifier,
            "content": block.content,
            "config_json": block.config_json,
            "display_order": block.display_order,
        } for block in db.query(ProjectContentBlock).filter(ProjectContentBlock.section_id == section.id, ProjectContentBlock.is_visible.is_(True)).order_by(ProjectContentBlock.display_order, ProjectContentBlock.id).all()],
    } for section in db.query(ProjectSection).filter(ProjectSection.project_id == item.id, ProjectSection.is_visible.is_(True), ProjectSection.is_published.is_(True)).order_by(ProjectSection.display_order, ProjectSection.id).all()]
    data["resources"] = [{
        "id": resource.id,
        "label": resource.label,
        "url": resource.url,
        "resource_type": resource.resource_type,
        "description": resource.description,
        "sort_order": resource.sort_order,
    } for resource in db.query(ProjectResource).filter(ProjectResource.project_id == item.id, ProjectResource.is_published.is_(True)).order_by(ProjectResource.sort_order, ProjectResource.id).all()]
    return data

@router.get("/site")
def get_site(lang: Literal["id", "en"] = Query("id"), db: Session = Depends(get_db)):
    profile = db.query(SiteProfile).first()
    if not profile:
        raise HTTPException(503, "Data profil belum diinisialisasi.")
    skills = db.query(Skill).filter(Skill.is_visible.is_(True)).order_by(Skill.sort_order, Skill.id).all()
    experiences = db.query(Experience).filter(Experience.is_visible.is_(True)).order_by(Experience.kind, Experience.sort_order, Experience.id).all()
    portfolios = db.query(Portfolio).filter(Portfolio.is_published.is_(True)).order_by(Portfolio.sort_order, Portfolio.id).all()
    projects = db.query(Project).filter(Project.is_published.is_(True)).order_by(Project.sort_order, Project.id).all()
    pages = db.query(PageContent).filter(PageContent.is_visible.is_(True)).all()
    settings = {
        setting.key: setting.value
        for setting in db.query(SiteSetting).filter(SiteSetting.key.like("public.%")).all()
    }
    localized_profile = localized_content(db,"profile",profile.id,lang,{"name":profile.name,"role":profile.role,"location":profile.location,"intro":profile.intro,"about":profile.about})
    return {
        "language":lang,
        "profile": {**localized_profile,"email":profile.email,"linkedin_url":profile.linkedin_url,"github_url":profile.github_url},
        "skills": [{"id":s.id,"name":s.name,"level":s.level,"tools":s.tools,"kind":s.kind,"sort_order":s.sort_order} for s in skills],
        "experiences": [{"id":e.id,"kind":e.kind,"title":e.title,"organization":e.organization,"location":e.location,"start_date":e.start_date,"end_date":e.end_date,"description":e.description,"sort_order":e.sort_order} for e in experiences],
        "portfolios": [portfolio_dict(item,db,lang) for item in portfolios],
        "projects": [project_dict(p,db,lang) for p in projects],
        "pages": [{"slug":p.slug,**localized_content(db,"page",p.id,lang,{"title":p.title,"subtitle":p.subtitle,"body":p.body})} for p in pages],
        "settings": settings,
    }

@router.post("/contact", status_code=201)
def send_contact(payload: ContactInput, request: Request, db: Session = Depends(get_db)):
    rate_limiter.check(request, "contact", limit=5, window_seconds=10 * 60)
    message = ContactMessage(name=payload.name,email=str(payload.email),subject=payload.subject,message=payload.message)
    db.add(message)
    db.commit()
    return {"message":"Pesan berhasil disimpan. Terima kasih telah menghubungi saya." if payload.language_code == "id" else "Message received. Thank you for getting in touch."}
