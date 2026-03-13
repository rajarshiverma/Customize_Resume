"""
Pydantic data models for resume information.

These models define the structure for:
- Personal information
- Work experience
- Education
- Skills
- Projects
- Complete resume structure

All models include validation and JSON serialization support.
"""

from datetime import date
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field, field_validator
from enum import Enum


class SkillLevel(str, Enum):
    """Proficiency level for skills."""
    BEGINNER = "beginner"
    INTERMEDIATE = "intermediate"
    ADVANCED = "advanced"
    EXPERT = "expert"


class ContactInfo(BaseModel):
    """
    Contact information for the resume.

    Contains all ways to reach the candidate.
    """
    email: str = Field(
        ...,
        description="Email address",
        examples=["john.doe@example.com"]
    )

    phone: Optional[str] = Field(
        None,
        description="Phone number",
        examples=["+1-555-123-4567"]
    )

    linkedin: Optional[str] = Field(
        None,
        description="LinkedIn profile URL",
        examples=["https://linkedin.com/in/johndoe"]
    )

    github: Optional[str] = Field(
        None,
        description="GitHub profile URL",
        examples=["https://github.com/johndoe"]
    )

    website: Optional[str] = Field(
        None,
        description="Personal website or portfolio",
        examples=["https://johndoe.com"]
    )

    location: Optional[str] = Field(
        None,
        description="City and state/country",
        examples=["San Francisco, CA", "New York, NY"]
    )

    @field_validator('email')
    @classmethod
    def validate_email(cls, v: str) -> str:
        """Ensure email contains @ symbol."""
        if '@' not in v:
            raise ValueError('Invalid email address')
        return v.lower()


class PersonalInfo(BaseModel):
    """
    Personal/header information for the resume.
    """
    name: str = Field(
        ...,
        min_length=2,
        description="Full name",
        examples=["John Doe"]
    )

    title: str = Field(
        ...,
        description="Professional title or headline",
        examples=["Senior Software Engineer", "Full Stack Developer"]
    )

    summary: str = Field(
        ...,
        min_length=50,
        description="Professional summary or objective (2-3 sentences)",
        examples=["Experienced software engineer with 5+ years building scalable web applications..."]
    )

    contact: ContactInfo = Field(
        ...,
        description="Contact information"
    )


class BulletPoint(BaseModel):
    """
    A single bullet point/achievement in an experience or project.

    Each bullet point has:
    - The text describing the achievement
    - Keywords that make it relevant to certain jobs
    - An importance score (higher = more impressive)
    """
    text: str = Field(
        ...,
        min_length=10,
        description="Achievement description using action verbs",
        examples=["Reduced API response time by 40% through caching optimization"]
    )

    keywords: List[str] = Field(
        default_factory=list,
        description="Technical keywords and concepts in this bullet",
        examples=[["Python", "API", "caching", "performance"]]
    )

    importance_score: float = Field(
        default=0.5,
        ge=0.0,
        le=1.0,
        description="Importance/impressiveness (0-1, higher is better)"
    )

    @field_validator('keywords', mode='before')
    @classmethod
    def lowercase_keywords(cls, v):
        """Convert all keywords to lowercase for consistent matching."""
        if isinstance(v, list):
            return [k.lower() if isinstance(k, str) else k for k in v]
        return v


class Experience(BaseModel):
    """
    Work experience entry.

    Contains job title, company, dates, and achievements.
    """
    company: str = Field(
        ...,
        description="Company name",
        examples=["Google", "Microsoft"]
    )

    title: str = Field(
        ...,
        description="Job title",
        examples=["Senior Software Engineer", "Tech Lead"]
    )

    location: Optional[str] = Field(
        None,
        description="Job location",
        examples=["San Francisco, CA", "Remote"]
    )

    start_date: date = Field(
        ...,
        description="Start date of employment"
    )

    end_date: Optional[date] = Field(
        None,
        description="End date (None if current position)"
    )

    description: Optional[str] = Field(
        None,
        description="Brief description of role/team",
        examples=["Led a team of 5 engineers building cloud infrastructure"]
    )

    bullet_points: List[BulletPoint] = Field(
        default_factory=list,
        description="Achievements and responsibilities"
    )

    keywords: List[str] = Field(
        default_factory=list,
        description="Overall keywords for this experience",
        examples=[["Python", "AWS", "microservices", "leadership"]]
    )

    relevance_score: float = Field(
        default=0.5,
        ge=0.0,
        le=1.0,
        description="How relevant this experience is (set by customization)"
    )

    @field_validator('end_date')
    @classmethod
    def validate_dates(cls, v, info):
        """Ensure end_date is after start_date."""
        if v is not None and 'start_date' in info.data:
            if v < info.data['start_date']:
                raise ValueError('end_date must be after start_date')
        return v

    @property
    def is_current(self) -> bool:
        """Check if this is a current position."""
        return self.end_date is None

    @property
    def duration_months(self) -> int:
        """Calculate duration in months."""
        end = self.end_date or date.today()
        start = self.start_date
        return (end.year - start.year) * 12 + (end.month - start.month)


class Education(BaseModel):
    """
    Education entry.
    """
    institution: str = Field(
        ...,
        description="University or school name",
        examples=["Stanford University", "MIT"]
    )

    degree: str = Field(
        ...,
        description="Degree type and major",
        examples=["B.S. in Computer Science", "M.S. in Data Science"]
    )

    location: Optional[str] = Field(
        None,
        description="Institution location",
        examples=["Stanford, CA"]
    )

    graduation_date: date = Field(
        ...,
        description="Graduation date (or expected)"
    )

    gpa: Optional[float] = Field(
        None,
        ge=0.0,
        le=4.0,
        description="GPA (0-4 scale)"
    )

    honors: Optional[List[str]] = Field(
        None,
        description="Honors, awards, or distinctions",
        examples=[["Summa Cum Laude", "Dean's List"]]
    )

    relevant_coursework: Optional[List[str]] = Field(
        None,
        description="Relevant courses",
        examples=[["Machine Learning", "Algorithms", "Databases"]]
    )


class Skill(BaseModel):
    """
    A single skill with proficiency level.
    """
    name: str = Field(
        ...,
        description="Skill name",
        examples=["Python", "React", "AWS"]
    )

    level: SkillLevel = Field(
        default=SkillLevel.INTERMEDIATE,
        description="Proficiency level"
    )

    years: Optional[int] = Field(
        None,
        ge=0,
        description="Years of experience with this skill"
    )


class SkillCategory(BaseModel):
    """
    Group of related skills.

    Examples: "Programming Languages", "Frameworks", "Tools"
    """
    category: str = Field(
        ...,
        description="Category name",
        examples=["Programming Languages", "Cloud Platforms", "Frameworks"]
    )

    skills: List[Skill] = Field(
        ...,
        description="Skills in this category"
    )


class Project(BaseModel):
    """
    Personal or professional project.
    """
    name: str = Field(
        ...,
        description="Project name",
        examples=["E-commerce Platform", "ML Image Classifier"]
    )

    description: str = Field(
        ...,
        min_length=20,
        description="Brief project description",
        examples=["Built a full-stack e-commerce platform with React and Django"]
    )

    technologies: List[str] = Field(
        default_factory=list,
        description="Technologies used",
        examples=[["React", "Django", "PostgreSQL", "AWS"]]
    )

    bullet_points: List[BulletPoint] = Field(
        default_factory=list,
        description="Key achievements and features"
    )

    url: Optional[str] = Field(
        None,
        description="Project URL or demo link",
        examples=["https://github.com/user/project"]
    )

    date: Optional[date] = Field(
        None,
        description="Project completion or start date"
    )

    relevance_score: float = Field(
        default=0.5,
        ge=0.0,
        le=1.0,
        description="How relevant this project is (set by customization)"
    )


class Certification(BaseModel):
    """
    Professional certification or credential.
    """
    name: str = Field(
        ...,
        description="Certification name",
        examples=["AWS Certified Solutions Architect", "Google Cloud Professional"]
    )

    issuer: str = Field(
        ...,
        description="Issuing organization",
        examples=["Amazon Web Services", "Google Cloud"]
    )

    date: date = Field(
        ...,
        description="Date earned"
    )

    expiry_date: Optional[date] = Field(
        None,
        description="Expiration date (if applicable)"
    )

    credential_id: Optional[str] = Field(
        None,
        description="Credential ID or verification code"
    )

    url: Optional[str] = Field(
        None,
        description="Verification URL"
    )


class Resume(BaseModel):
    """
    Complete resume data structure.

    This is the master resume containing ALL information.
    Customized resumes will be subsets of this data.
    """
    personal_info: PersonalInfo = Field(
        ...,
        description="Personal and contact information"
    )

    experiences: List[Experience] = Field(
        default_factory=list,
        description="Work experience entries"
    )

    education: List[Education] = Field(
        default_factory=list,
        description="Education entries"
    )

    skills: List[SkillCategory] = Field(
        default_factory=list,
        description="Skills grouped by category"
    )

    projects: List[Project] = Field(
        default_factory=list,
        description="Projects to showcase"
    )

    certifications: List[Certification] = Field(
        default_factory=list,
        description="Professional certifications"
    )

    metadata: Dict[str, Any] = Field(
        default_factory=dict,
        description="Additional metadata (creation date, version, etc.)"
    )

    @property
    def all_keywords(self) -> List[str]:
        """
        Extract all keywords from the resume.

        Combines keywords from experiences, projects, skills, etc.
        Useful for matching against job descriptions.
        """
        keywords = set()

        # From experiences
        for exp in self.experiences:
            keywords.update(exp.keywords)
            for bp in exp.bullet_points:
                keywords.update(bp.keywords)

        # From projects
        for proj in self.projects:
            keywords.update(proj.technologies)
            for bp in proj.bullet_points:
                keywords.update(bp.keywords)

        # From skills
        for cat in self.skills:
            for skill in cat.skills:
                keywords.add(skill.name.lower())

        return sorted(list(keywords))

    def get_total_experience_years(self) -> float:
        """
        Calculate total years of work experience.

        Returns:
            Total years (as float, e.g., 3.5 years)
        """
        total_months = sum(exp.duration_months for exp in self.experiences)
        return round(total_months / 12, 1)

    model_config = {
        "json_schema_extra": {
            "example": {
                "personal_info": {
                    "name": "John Doe",
                    "title": "Senior Software Engineer",
                    "summary": "Experienced software engineer...",
                    "contact": {
                        "email": "john@example.com",
                        "phone": "+1-555-0100",
                        "linkedin": "https://linkedin.com/in/johndoe",
                        "github": "https://github.com/johndoe",
                        "location": "San Francisco, CA"
                    }
                },
                "experiences": [],
                "education": [],
                "skills": [],
                "projects": [],
                "certifications": []
            }
        }
    }
