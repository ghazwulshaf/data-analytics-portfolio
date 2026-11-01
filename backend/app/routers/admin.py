import json
import re
from pathlib import Path
from uuid import uuid4
import bleach
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.orm import Session
from ..database import get_db
from ..models import SiteProfile, Skill, Portfolio, PortfolioGalleryImage, Project, ProjectGalleryImage, PageContent, SiteSetting, ContactMessage, AdminUser
from ..schemas import ProfileInput, SkillInput, SkillOutput, PortfolioInput, ProjectInput, PageInput, SettingInput
from ..security import get_current_admin
from ..config import settings

router = APIRouter(prefix="/api/admin", tags=["Admin management"], dependencies=[Depends(get_current_admin)])

@router.get("/overview")
def overview(db: Session = Depends(get_db)):
    return {"portfolios":db.query(Portfolio).count(),"projects":db.query(Project).count(),"published_projects":db.query(Project).filter(Project.is_published.is_(True)).count(),"skills":db.query(Skill).count(),"messages":db.query(ContactMessage).count(),"unread_messages":db.query(ContactMessage).filter(ContactMessage.is_read.is_(False)).count()}

@router.get("/profile")
def get_profile(db: Session = Depends(get_db)):
    p=db.query(SiteProfile).first()
    return {c:getattr(p,c) for c in ["name","role","location","email","intro","about","linkedin_url","github_url"]}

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
    return {"id":p.id,"slug":p.slug,"title":p.title,"category":p.category,"year":p.year,"project_type":p.project_type,"summary":p.summary,"detail_html":p.detail_html,"portfolio_id":p.portfolio_id,"gallery_images":[{"image_url":image.image_url,"alt_text":image.alt_text,"sort_order":image.sort_order} for image in p.gallery_images],"problem":p.problem,"approach":json.loads(p.approach_json or "[]"),"outcome":p.outcome,"tools":json.loads(p.tools_json or "[]"),"metric":p.metric,"tone":p.tone,"cover_image":p.cover_image,"featured":p.featured,"is_published":p.is_published,"sort_order":p.sort_order}

def apply_project(item,payload):
    data=payload.model_dump()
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
