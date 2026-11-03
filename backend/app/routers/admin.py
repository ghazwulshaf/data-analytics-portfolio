import json
import re
from pathlib import Path
from uuid import uuid4
import bleach
from pydantic import ValidationError
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.orm import Session
from ..database import get_db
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
from ..config import settings

router = APIRouter(prefix="/api/admin", tags=["Admin management"], dependencies=[Depends(get_current_admin)])

@router.get("/overview")
def overview(db: Session = Depends(get_db)):
    return {"portfolios":db.query(Portfolio).count(),"projects":db.query(Project).count(),"published_projects":db.query(Project).filter(Project.is_published.is_(True)).count(),"skills":db.query(Skill).count(),"messages":db.query(ContactMessage).count(),"unread_messages":db.query(ContactMessage).filter(ContactMessage.is_read.is_(False)).count()}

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
@router.post("/upload")
async def upload_image(file:UploadFile=File(...)):
    if file.content_type not in ALLOWED_TYPES: raise HTTPException(415,"Format file harus JPG, PNG, WEBP, atau GIF.")
    content=await file.read(settings.max_upload_mb*1024*1024+1)
    if len(content)>settings.max_upload_mb*1024*1024: raise HTTPException(413,f"Ukuran file maksimal {settings.max_upload_mb} MB.")
    signatures = {
        "image/jpeg": lambda b: b.startswith(b"\xff\xd8\xff"),
        "image/png": lambda b: b.startswith(b"\x89PNG\r\n\x1a\n"),
        "image/webp": lambda b: len(b) >= 12 and b[:4] == b"RIFF" and b[8:12] == b"WEBP",
        "image/gif": lambda b: b.startswith((b"GIF87a", b"GIF89a")),
    }
    if not signatures[file.content_type](content):
        raise HTTPException(415, "Isi file tidak cocok dengan tipe gambar yang dikirim.")
    suffix=ALLOWED_TYPES[file.content_type]
    name=f"{uuid4().hex}{suffix}"
    target=settings.uploads_path/name
    target.write_bytes(content)
    return {"filename":name,"url":f"/uploads/{name}","size":len(content)}
