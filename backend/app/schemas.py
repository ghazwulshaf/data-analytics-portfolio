from pydantic import BaseModel, ConfigDict, EmailStr, Field
from typing import Optional

class LoginInput(BaseModel):
    username: str = Field(min_length=1, max_length=80)
    password: str = Field(min_length=1, max_length=200)
class TokenOutput(BaseModel):
    access_token: str
    token_type: str = "bearer"

class ProfileInput(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    role: str = Field(max_length=120)
    location: str = Field(max_length=120)
    email: EmailStr
    intro: str = Field(max_length=1500)
    about: str = Field(max_length=5000)
    linkedin_url: str = ""
    github_url: str = ""
class ProfileOutput(ProfileInput):
    model_config = ConfigDict(from_attributes=True)

class SkillInput(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    level: str = Field(max_length=80)
    tools: str = Field(max_length=500)
    sort_order: int = 0
    is_visible: bool = True
class SkillOutput(SkillInput):
    id: int
    model_config = ConfigDict(from_attributes=True)

class GalleryImageInput(BaseModel):
    image_url: str = Field(min_length=1, max_length=500)
    alt_text: str = Field(default="", max_length=255)
    sort_order: int = 0

class PortfolioInput(BaseModel):
    slug: str = Field(pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$", max_length=180)
    title: str = Field(min_length=1, max_length=180)
    category: str = "Data Analysis"
    year: str = "2026"
    project_type: str = "Business Intelligence"
    summary: str = ""
    detail_html: str = Field(default="", max_length=200000)
    problem: str = ""
    approach: list[str] = Field(default_factory=list)
    outcome: str = ""
    gallery_images: list[GalleryImageInput] = Field(default_factory=list)
    tools: list[str] = Field(default_factory=list)
    metric: str = ""
    tone: str = "green"
    cover_image: str = ""
    featured: bool = False
    is_published: bool = True
    sort_order: int = 0

class ProjectInput(BaseModel):
    slug: str = Field(pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$", max_length=180)
    title: str = Field(min_length=1, max_length=180)
    category: str = "Data Analysis"
    year: str = "2026"
    project_type: str = "Business Intelligence"
    summary: str = ""
    detail_html: str = Field(default="", max_length=200000)
    portfolio_id: Optional[int] = None
    gallery_images: list[GalleryImageInput] = Field(default_factory=list)
    problem: str = ""
    approach: list[str] = Field(default_factory=list)
    outcome: str = ""
    tools: list[str] = Field(default_factory=list)
    metric: str = ""
    tone: str = "green"
    cover_image: str = ""
    featured: bool = False
    is_published: bool = True
    sort_order: int = 0
class ProjectOutput(ProjectInput):
    id: int
    model_config = ConfigDict(from_attributes=True)

class PageInput(BaseModel):
    slug: str = Field(pattern=r"^(home|about|portfolio|projects|contact)$")
    title: str = ""
    subtitle: str = ""
    body: str = ""
    is_visible: bool = True
class PageOutput(PageInput):
    id: int
    model_config = ConfigDict(from_attributes=True)

class SettingInput(BaseModel):
    key: str = Field(min_length=1, max_length=100, pattern=r"^[a-zA-Z0-9_.-]+$")
    value: str = Field(max_length=2000)
class SettingOutput(SettingInput):
    id: int
    model_config = ConfigDict(from_attributes=True)

class ContactInput(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    email: EmailStr
    subject: str = Field(default="", max_length=200)
    message: str = Field(min_length=5, max_length=5000)
class ContactOutput(BaseModel):
    id: int
    name: str
    email: str
    subject: str
    message: str
    is_read: bool
    created_at: str

class PasswordChangeInput(BaseModel):
    current_password: str = Field(min_length=1, max_length=200)
    new_password: str = Field(min_length=12, max_length=200)
