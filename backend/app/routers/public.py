import json
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from ..database import get_db
from ..models import SiteProfile, Skill, Portfolio, Project, PageContent, SiteSetting, ContactMessage
from ..schemas import ContactInput

router = APIRouter(prefix="/api/public", tags=["Public website"])

def project_dict(p):
    return {"id":p.id,"slug":p.slug,"title":p.title,"category":p.category,"year":p.year,"type":p.project_type,"project_type":p.project_type,"summary":p.summary,"detail_html":p.detail_html,"portfolio_id":p.portfolio_id,"gallery_images":[{"image_url":image.image_url,"alt_text":image.alt_text,"sort_order":image.sort_order} for image in p.gallery_images],"problem":p.problem,"approach":json.loads(p.approach_json or "[]"),"outcome":p.outcome,"tools":json.loads(p.tools_json or "[]"),"metric":p.metric,"tone":p.tone,"cover_image":p.cover_image,"featured":p.featured,"sort_order":p.sort_order}

def portfolio_dict(item):
    return {"id":item.id,"slug":item.slug,"title":item.title,"category":item.category,"year":item.year,"type":item.project_type,"project_type":item.project_type,"summary":item.summary,"detail_html":item.detail_html,"problem":item.problem,"approach":json.loads(item.approach_json or "[]"),"outcome":item.outcome,"gallery_images":[{"image_url":image.image_url,"alt_text":image.alt_text,"sort_order":image.sort_order} for image in item.gallery_images],"tools":json.loads(item.tools_json or "[]"),"metric":item.metric,"tone":item.tone,"cover_image":item.cover_image,"featured":item.featured,"sort_order":item.sort_order,"projects":[{"id":project.id,"slug":project.slug,"title":project.title,"summary":project.summary} for project in item.projects if project.is_published]}

@router.get("/site")
def get_site(db: Session = Depends(get_db)):
    profile = db.query(SiteProfile).first()
    if not profile:
        raise HTTPException(503, "Data profil belum diinisialisasi.")
    skills = db.query(Skill).filter(Skill.is_visible.is_(True)).order_by(Skill.sort_order, Skill.id).all()
    portfolios = db.query(Portfolio).filter(Portfolio.is_published.is_(True)).order_by(Portfolio.sort_order, Portfolio.id).all()
    projects = db.query(Project).filter(Project.is_published.is_(True)).order_by(Project.sort_order, Project.id).all()
    pages = db.query(PageContent).filter(PageContent.is_visible.is_(True)).all()
    settings = {s.key:s.value for s in db.query(SiteSetting).all()}
    return {
        "profile": {"name":profile.name,"role":profile.role,"location":profile.location,"email":profile.email,"intro":profile.intro,"about":profile.about,"linkedin_url":profile.linkedin_url,"github_url":profile.github_url},
        "skills": [{"id":s.id,"name":s.name,"level":s.level,"tools":s.tools,"sort_order":s.sort_order} for s in skills],
        "portfolios": [portfolio_dict(item) for item in portfolios],
        "projects": [project_dict(p) for p in projects],
        "pages": [{"slug":p.slug,"title":p.title,"subtitle":p.subtitle,"body":p.body} for p in pages],
        "settings": settings,
    }

@router.post("/contact", status_code=201)
def send_contact(payload: ContactInput, db: Session = Depends(get_db)):
    message = ContactMessage(name=payload.name,email=str(payload.email),subject=payload.subject,message=payload.message)
    db.add(message)
    db.commit()
    return {"message":"Pesan berhasil disimpan. Terima kasih telah menghubungi saya."}
