"""
Simplified Pydantic data models for resume - Pydantic v2 compatible.
"""

from datetime import date
from typing import List, Optional, Dict, Any, Union
from pydantic import BaseModel, Field, field_validator
from enum import Enum


class SkillLevel(str, Enum):
    BEGINNER = "beginner"
    INTERMEDIATE = "intermediate"
    ADVANCED = "advanced"
    EXPERT = "expert"


class ContactInfo(BaseModel):
    email: str
    phone: Optional[str] = None
    linkedin: Optional[str] = None
    github: Optional[str] = None
    website: Optional[str] = None
    location: Optional[str] = None


class PersonalInfo(BaseModel):
    name: str
    title: str
    summary: str
    contact: ContactInfo


class BulletPoint(BaseModel):
    text: str
    keywords: List[str] = Field(default_factory=list)
    importance_score: float = 0.5


class Experience(BaseModel):
    company: str
    title: str
    location: Optional[str] = None
    start_date: date
    end_date: Optional[date] = None
    description: Optional[str] = None
    bullet_points: List[BulletPoint] = Field(default_factory=list)
    keywords: List[str] = Field(default_factory=list)
    relevance_score: float = 0.5

    @property
    def is_current(self) -> bool:
        return self.end_date is None

    @property
    def duration_months(self) -> int:
        end = self.end_date or date.today()
        start = self.start_date
        return (end.year - start.year) * 12 + (end.month - start.month)


class Education(BaseModel):
    institution: str
    degree: str
    location: Optional[str] = None
    graduation_date: date
    gpa: Optional[float] = None
    honors: Optional[List[str]] = None
    relevant_coursework: Optional[List[str]] = None


class Skill(BaseModel):
    name: str
    level: SkillLevel = SkillLevel.INTERMEDIATE
    years: Optional[int] = None


class SkillCategory(BaseModel):
    category: str
    skills: List[Skill]


class Project(BaseModel):
    name: str
    description: str
    technologies: List[str] = Field(default_factory=list)
    bullet_points: List[BulletPoint] = Field(default_factory=list)
    url: Optional[str] = None
    date: Optional[date] = None
    relevance_score: float = 0.5


class Certification(BaseModel):
    name: str
    issuer: str
    date: date
    expiry_date: Optional[date] = None
    credential_id: Optional[str] = None
    url: Optional[str] = None


class Resume(BaseModel):
    personal_info: PersonalInfo
    experiences: List[Experience] = Field(default_factory=list)
    education: List[Education] = Field(default_factory=list)
    skills: List[SkillCategory] = Field(default_factory=list)
    projects: List[Project] = Field(default_factory=list)
    certifications: List[Certification] = Field(default_factory=list)
    metadata: Dict[str, Any] = Field(default_factory=dict)

    @property
    def all_keywords(self) -> List[str]:
        keywords = set()
        for exp in self.experiences:
            keywords.update(exp.keywords)
            for bp in exp.bullet_points:
                keywords.update(bp.keywords)
        for proj in self.projects:
            keywords.update(proj.technologies)
            for bp in proj.bullet_points:
                keywords.update(bp.keywords)
        for cat in self.skills:
            for skill in cat.skills:
                keywords.add(skill.name.lower())
        return sorted(list(keywords))

    def get_total_experience_years(self) -> float:
        total_months = sum(exp.duration_months for exp in self.experiences)
        return round(total_months / 12, 1)
