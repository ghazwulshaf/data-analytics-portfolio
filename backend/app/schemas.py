from datetime import date, datetime
from typing import Literal, Optional
from pydantic import BaseModel, ConfigDict, EmailStr, Field, HttpUrl, model_validator

class LoginInput(BaseModel):
    username: str = Field(min_length=1, max_length=80)
    password: str = Field(min_length=1, max_length=200)

class DatabasePasswordInput(BaseModel):
    password: str = Field(min_length=1, max_length=200)

class DatabaseUserPasswordChangeInput(BaseModel):
    admin_password: str = Field(min_length=1, max_length=200)
    username: str = Field(min_length=1, max_length=80)
    old_password: str = Field(min_length=1, max_length=200)
    new_password: str = Field(min_length=12, max_length=200)
    confirm_password: str = Field(min_length=12, max_length=200)

    @model_validator(mode="after")
    def validate_confirmation(self):
        if self.new_password != self.confirm_password:
            raise ValueError("Konfirmasi password baru tidak sama.")
        if self.new_password == self.old_password:
            raise ValueError("Password baru harus berbeda dari password lama.")
        return self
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
    kind: Literal["tool", "capability"] = "capability"
    sort_order: int = 0
    is_visible: bool = True
class SkillOutput(SkillInput):
    id: int
    model_config = ConfigDict(from_attributes=True)

class ExperienceInput(BaseModel):
    kind: Literal["work", "organization"] = "work"
    title: str = Field(min_length=1, max_length=180)
    organization: str = Field(min_length=1, max_length=180)
    location: str = Field(default="", max_length=180)
    start_date: str = Field(default="", max_length=30)
    end_date: str = Field(default="", max_length=30)
    description: str = Field(default="", max_length=5000)
    sort_order: int = 0
    is_visible: bool = True

class GalleryImageInput(BaseModel):
    image_url: str = Field(min_length=1, max_length=500)
    alt_text: str = Field(default="", max_length=255)
    sort_order: int = 0

class PortfolioCategoryInput(BaseModel):
    slug: str = Field(pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$", max_length=180)
    name: str = Field(min_length=1, max_length=180)
    short_description: str = Field(default="", max_length=1000)
    full_description: str = Field(default="", max_length=10000)
    icon: str = Field(default="", max_length=255)
    cover_image: str = Field(default="", max_length=500)
    display_order: int = 0
    featured: bool = False
    is_published: bool = True
    seo_title: str = Field(default="", max_length=180)
    seo_description: str = Field(default="", max_length=1000)

class PortfolioCategoryOutput(PortfolioCategoryInput):
    id: int
    created_at: datetime | None = None
    updated_at: datetime | None = None
    model_config = ConfigDict(from_attributes=True)

class PortfolioSpecializationInput(BaseModel):
    category_id: int
    name: str = Field(min_length=1, max_length=180)
    slug: str = Field(pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$", max_length=180)
    short_description: str = Field(default="", max_length=1000)
    full_description: str = Field(default="", max_length=10000)
    icon: str = Field(default="", max_length=255)
    display_order: int = 0
    is_published: bool = True

class PortfolioSpecializationOutput(PortfolioSpecializationInput):
    id: int
    created_at: datetime | None = None
    updated_at: datetime | None = None
    model_config = ConfigDict(from_attributes=True)

class TechnologyInput(BaseModel):
    name: str = Field(min_length=1, max_length=180)
    slug: str = Field(pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$", max_length=180)
    description: str = Field(default="", max_length=2000)
    icon: str = Field(default="", max_length=255)
    display_order: int = 0
    is_published: bool = True

class TechnologyOutput(TechnologyInput):
    id: int
    created_at: datetime | None = None
    updated_at: datetime | None = None
    model_config = ConfigDict(from_attributes=True)

class CatalogMethodologyInput(BaseModel):
    name: str = Field(min_length=1, max_length=180)
    slug: str = Field(pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$", max_length=180)
    description: str = Field(default="", max_length=2000)
    display_order: int = 0
    is_published: bool = True

class MethodologyOutput(CatalogMethodologyInput):
    id: int
    created_at: datetime | None = None
    updated_at: datetime | None = None
    model_config = ConfigDict(from_attributes=True)

class ProjectSectionInput(BaseModel):
    title: str = Field(default="", max_length=180)
    slug: str = Field(default="", max_length=180)
    description: str = Field(default="", max_length=2000)
    section_type: str = Field(default="custom", max_length=80)
    template_name: str = Field(default="custom", max_length=80)
    display_order: int = 0
    is_visible: bool = True
    is_published: bool = True
    layout: str = Field(default="default", max_length=80)

class ProjectSectionOutput(ProjectSectionInput):
    id: int
    project_id: int
    created_at: datetime | None = None
    updated_at: datetime | None = None
    model_config = ConfigDict(from_attributes=True)

class ProjectContentBlockInput(BaseModel):
    block_type: str = Field(default="rich_text", max_length=80)
    title: str = Field(default="", max_length=180)
    identifier: str = Field(default="", max_length=180)
    content: str = Field(default="", max_length=200000)
    config_json: dict | None = None
    display_order: int = 0
    is_visible: bool = True

class ProjectContentBlockOutput(ProjectContentBlockInput):
    id: int
    section_id: int
    created_at: datetime | None = None
    updated_at: datetime | None = None
    model_config = ConfigDict(from_attributes=True)

class ProjectResourceInput(BaseModel):
    label: str = Field(default="", max_length=180)
    url: str = Field(default="", max_length=1000)
    resource_type: str = Field(default="external", max_length=80)
    description: str = Field(default="", max_length=2000)
    sort_order: int = 0
    is_published: bool = True

class ProjectResourceOutput(ProjectResourceInput):
    id: int
    project_id: int
    created_at: datetime | None = None
    updated_at: datetime | None = None
    model_config = ConfigDict(from_attributes=True)

class DatasetInfoInput(BaseModel):
    title: str = Field(default="", max_length=180)
    source: str = Field(default="", max_length=1000)
    description: str = Field(default="", max_length=5000)
    file_format: str = Field(default="", max_length=100)
    records_count: int | None = Field(default=None, ge=0)
    variables_count: int | None = Field(default=None, ge=0)
    collection_period: str = Field(default="", max_length=180)
    limitations: str = Field(default="", max_length=5000)
    privacy_notes: str = Field(default="", max_length=5000)

class DataPreparationInput(BaseModel):
    acquisition: str = Field(default="", max_length=5000)
    cleaning: str = Field(default="", max_length=5000)
    missing_values: str = Field(default="", max_length=5000)
    duplicates: str = Field(default="", max_length=5000)
    transformations: str = Field(default="", max_length=5000)
    integration: str = Field(default="", max_length=5000)
    feature_engineering: str = Field(default="", max_length=5000)
    quality_checks: str = Field(default="", max_length=5000)

class ExploratoryAnalysisInput(BaseModel):
    objectives: list[str] = Field(default_factory=list, max_length=30)
    variables_examined: list[str] = Field(default_factory=list, max_length=100)
    statistical_summaries: str = Field(default="", max_length=5000)
    distribution_analysis: str = Field(default="", max_length=5000)
    correlation_analysis: str = Field(default="", max_length=5000)
    trends_and_patterns: str = Field(default="", max_length=5000)

class MethodologyInput(BaseModel):
    analytical_approach: str = Field(default="", max_length=5000)
    statistical_methods: list[str] = Field(default_factory=list, max_length=30)
    business_methods: list[str] = Field(default_factory=list, max_length=30)
    algorithms: list[str] = Field(default_factory=list, max_length=30)
    assumptions: list[str] = Field(default_factory=list, max_length=30)
    evaluation_criteria: list[str] = Field(default_factory=list, max_length=30)

class FindingInput(BaseModel):
    title: str = Field(min_length=1, max_length=180)
    description: str = Field(default="", max_length=5000)
    evidence: str = Field(default="", max_length=5000)
    visualization_id: str | None = Field(default=None, max_length=100)
    business_implications: str = Field(default="", max_length=5000)
    sort_order: int = 0

class RecommendationInput(BaseModel):
    title: str = Field(min_length=1, max_length=180)
    description: str = Field(default="", max_length=5000)
    priority: Literal["low", "medium", "high"] = "medium"
    expected_impact: str = Field(default="", max_length=2000)
    implementation_considerations: str = Field(default="", max_length=3000)
    sort_order: int = 0

class ProjectOutcomesInput(BaseModel):
    key_outcomes: list[str] = Field(default_factory=list, max_length=30)
    quantitative_results: list[str] = Field(default_factory=list, max_length=30)
    business_value: str = Field(default="", max_length=5000)
    limitations: str = Field(default="", max_length=5000)
    lessons_learned: str = Field(default="", max_length=5000)
    conclusion: str = Field(default="", max_length=5000)

class VisualizationInput(BaseModel):
    title: str = Field(min_length=1, max_length=180)
    description: str = Field(default="", max_length=3000)
    media_reference: str = Field(default="", max_length=1000)
    alt_text: str = Field(default="", max_length=500)
    source_notes: str = Field(default="", max_length=2000)
    display_order: int = 0

class ReferenceInput(BaseModel):
    title: str = Field(min_length=1, max_length=180)
    url: str = Field(default="", max_length=1000)
    resource_type: str = Field(default="other", max_length=50)
    description: str = Field(default="", max_length=2000)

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
    model_config = ConfigDict(extra="forbid")
    slug: str = Field(pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$", max_length=180)
    title: str = Field(min_length=1, max_length=180)
    category: str = "Data Analysis"
    year: str = "2026"
    project_type: str = "Business Intelligence"
    summary: str = ""
    detail_html: str = Field(default="", max_length=200000)
    portfolio_id: int | None = None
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
    industry: str | None = Field(default=None, max_length=120)
    start_date: date | None = None
    completion_date: date | None = None
    duration: str | None = Field(default=None, max_length=120)
    publication_date: datetime | None = None
    seo_title: str | None = Field(default=None, max_length=180)
    seo_description: str | None = Field(default=None, max_length=1000)
    business_background: str | None = Field(default=None, max_length=10000)
    dataset_info: DatasetInfoInput | None = None
    data_preparation: DataPreparationInput | None = None
    exploratory_analysis: ExploratoryAnalysisInput | None = None
    methodology: MethodologyInput | None = None
    objectives: list[str] = Field(default_factory=list, max_length=30)
    research_questions: list[str] = Field(default_factory=list, max_length=30)
    expected_outcomes: list[str] = Field(default_factory=list, max_length=30)
    findings: list[FindingInput] = Field(default_factory=list, max_length=50)
    recommendations: list[RecommendationInput] = Field(default_factory=list, max_length=50)
    outcomes: ProjectOutcomesInput | None = None
    visualizations: list[VisualizationInput] = Field(default_factory=list, max_length=50)
    references: list[ReferenceInput] = Field(default_factory=list, max_length=50)

    @model_validator(mode="after")
    def dates_are_ordered(self):
        if self.start_date and self.completion_date and self.completion_date < self.start_date:
            raise ValueError("Completion date must not precede the start date.")
        return self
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
    language_code: Literal["id", "en"] = "id"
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

class ContentTranslationInput(BaseModel):
    content: dict[str, object]

class ContentTranslationOutput(BaseModel):
    language_code: Literal["id", "en"]
    content: dict[str, object]
    is_complete: bool

class ProjectTranslationContent(BaseModel):
    title: str = Field(default="", max_length=180)
    summary: str = Field(default="", max_length=5000)
    overview: str = Field(default="", max_length=10000)
    business_background: str = Field(default="", max_length=10000)
    problem_statement: str = Field(default="", max_length=10000)
    objectives: list[str] = Field(default_factory=list, max_length=30)
    research_questions: list[str] = Field(default_factory=list, max_length=30)
    expected_outcomes: list[str] = Field(default_factory=list, max_length=30)
    dataset_info: DatasetInfoInput = Field(default_factory=DatasetInfoInput)
    data_preparation: DataPreparationInput = Field(default_factory=DataPreparationInput)
    exploratory_analysis: ExploratoryAnalysisInput = Field(default_factory=ExploratoryAnalysisInput)
    methodology: MethodologyInput = Field(default_factory=MethodologyInput)
    findings: list[FindingInput] = Field(default_factory=list, max_length=50)
    recommendations: list[RecommendationInput] = Field(default_factory=list, max_length=50)
    outcomes: ProjectOutcomesInput = Field(default_factory=ProjectOutcomesInput)
    visualizations: list[VisualizationInput] = Field(default_factory=list, max_length=50)
    references: list[ReferenceInput] = Field(default_factory=list, max_length=50)
    seo_title: str = Field(default="", max_length=180)
    seo_description: str = Field(default="", max_length=1000)

class PageTranslationContent(BaseModel):
    title: str = Field(default="", max_length=180)
    subtitle: str = Field(default="", max_length=3000)
    body: str = Field(default="", max_length=10000)

class ProfileTranslationContent(BaseModel):
    name: str = Field(default="", max_length=120)
    role: str = Field(default="", max_length=120)
    location: str = Field(default="", max_length=120)
    intro: str = Field(default="", max_length=1500)
    about: str = Field(default="", max_length=5000)
