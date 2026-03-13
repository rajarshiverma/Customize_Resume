"""
Pydantic data models for job descriptions and customization results.

These models define:
- Job description structure and parsed information
- Keywords and requirements extracted from job postings
- Customization decisions made by the AI
- Matching scores and relevance calculations
"""

from datetime import datetime
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field, HttpUrl
from enum import Enum


class ExperienceLevel(str, Enum):
    """Experience level required for the job."""
    ENTRY = "entry"
    JUNIOR = "junior"
    MID = "mid"
    SENIOR = "senior"
    STAFF = "staff"
    PRINCIPAL = "principal"
    LEAD = "lead"
    DIRECTOR = "director"


class JobType(str, Enum):
    """Type of employment."""
    FULL_TIME = "full_time"
    PART_TIME = "part_time"
    CONTRACT = "contract"
    INTERNSHIP = "internship"
    TEMPORARY = "temporary"


class WorkMode(str, Enum):
    """Work location arrangement."""
    REMOTE = "remote"
    ONSITE = "onsite"
    HYBRID = "hybrid"


class ParsedRequirements(BaseModel):
    """
    Structured requirements extracted from job description.

    AI parses the job posting and extracts these fields.
    """

    # Technical skills mentioned
    required_skills: List[str] = Field(
        default_factory=list,
        description="Must-have technical skills",
        examples=[["Python", "AWS", "Docker", "Kubernetes"]]
    )

    preferred_skills: List[str] = Field(
        default_factory=list,
        description="Nice-to-have skills",
        examples=[["Go", "Terraform", "Redis"]]
    )

    # Domain expertise
    domain_knowledge: List[str] = Field(
        default_factory=list,
        description="Industry/domain expertise required",
        examples=[["Machine Learning", "Cloud Architecture", "DevOps"]]
    )

    # Experience requirements
    years_experience: Optional[int] = Field(
        None,
        ge=0,
        description="Minimum years of experience required"
    )

    experience_level: Optional[ExperienceLevel] = Field(
        None,
        description="Seniority level"
    )

    # Responsibilities (what you'll do)
    key_responsibilities: List[str] = Field(
        default_factory=list,
        description="Main job responsibilities",
        examples=[["Design scalable systems", "Lead technical initiatives"]]
    )

    # Keywords for semantic matching
    all_keywords: List[str] = Field(
        default_factory=list,
        description="All important keywords from job description"
    )


class JobDescription(BaseModel):
    """
    Complete job description with metadata.

    This represents a job posting that we're customizing a resume for.
    """

    # Job metadata
    job_id: str = Field(
        ...,
        description="Unique identifier (generated from company+title+date)",
        examples=["google_senior_swe_2024_01_15"]
    )

    title: str = Field(
        ...,
        min_length=2,
        description="Job title",
        examples=["Senior Software Engineer", "ML Engineer"]
    )

    company: str = Field(
        ...,
        min_length=2,
        description="Company name",
        examples=["Google", "Amazon"]
    )

    location: Optional[str] = Field(
        None,
        description="Job location",
        examples=["San Francisco, CA", "Remote"]
    )

    work_mode: Optional[WorkMode] = Field(
        None,
        description="Remote/onsite/hybrid"
    )

    job_type: JobType = Field(
        default=JobType.FULL_TIME,
        description="Employment type"
    )

    # Raw job description text
    raw_description: str = Field(
        ...,
        min_length=50,
        description="Original job description text"
    )

    # Parsed/structured information (extracted by AI)
    parsed_requirements: Optional[ParsedRequirements] = Field(
        None,
        description="Structured requirements extracted by AI"
    )

    # Application details
    application_url: Optional[str] = Field(
        None,
        description="URL to apply",
        examples=["https://careers.google.com/jobs/12345"]
    )

    salary_range: Optional[str] = Field(
        None,
        description="Salary information if available",
        examples=["$150k - $200k", "Competitive"]
    )

    # Metadata
    created_at: datetime = Field(
        default_factory=datetime.now,
        description="When this job was added"
    )

    source: Optional[str] = Field(
        None,
        description="Where this job was found",
        examples=["LinkedIn", "Company Website", "Indeed"]
    )

    # For semantic caching (computed)
    embedding: Optional[List[float]] = Field(
        None,
        description="Vector embedding for semantic similarity (computed)"
    )

    @property
    def all_keywords(self) -> List[str]:
        """
        Get all keywords from job description.

        Combines parsed requirements into a single keyword list
        for matching against resume.
        """
        if not self.parsed_requirements:
            return []

        keywords = set()
        keywords.update(self.parsed_requirements.required_skills)
        keywords.update(self.parsed_requirements.preferred_skills)
        keywords.update(self.parsed_requirements.domain_knowledge)

        return sorted(list(keywords))


class ContentSelection(BaseModel):
    """
    Represents a decision about what content to include/exclude.

    Used to track which experiences, projects, bullet points, etc.
    were selected for the customized resume.
    """

    item_id: str = Field(
        ...,
        description="ID of the item (experience, project, etc.)"
    )

    item_type: str = Field(
        ...,
        description="Type of item",
        examples=["experience", "project", "skill", "bullet_point"]
    )

    included: bool = Field(
        ...,
        description="Whether this item is included in customized resume"
    )

    relevance_score: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="AI-computed relevance to job (0-1)"
    )

    reasoning: Optional[str] = Field(
        None,
        description="AI's explanation for including/excluding this item"
    )

    # For bullet points: which keywords match
    matched_keywords: List[str] = Field(
        default_factory=list,
        description="Job keywords that match this item"
    )


class CustomizationResult(BaseModel):
    """
    Result of customizing a resume for a specific job.

    Contains:
    - The customized resume JSON
    - Selection decisions (what was included/excluded)
    - Matching scores
    - AI reasoning
    """

    # Reference IDs
    job_id: str = Field(
        ...,
        description="ID of the job this resume is for"
    )

    resume_version: str = Field(
        default="master",
        description="Version of source resume used"
    )

    # Overall matching
    overall_match_score: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="Overall match score (0-1, higher is better)"
    )

    keyword_match_score: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="Keyword overlap score"
    )

    experience_match_score: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="Experience relevance score"
    )

    # Selection decisions
    selected_experiences: List[str] = Field(
        default_factory=list,
        description="IDs of selected experience entries"
    )

    selected_projects: List[str] = Field(
        default_factory=list,
        description="IDs of selected projects"
    )

    selected_skills: List[str] = Field(
        default_factory=list,
        description="Skills to highlight"
    )

    # Detailed selections (for each item)
    content_selections: List[ContentSelection] = Field(
        default_factory=list,
        description="Detailed selection decisions for all items"
    )

    # Modified content
    custom_summary: Optional[str] = Field(
        None,
        description="Customized profile summary for this job"
    )

    reordered_skills: Optional[List[str]] = Field(
        None,
        description="Skills reordered by relevance to job"
    )

    # AI reasoning
    customization_reasoning: str = Field(
        ...,
        description="AI's explanation of customization strategy"
    )

    # Metadata
    created_at: datetime = Field(
        default_factory=datetime.now,
        description="When this customization was created"
    )

    ai_model: str = Field(
        default="gemini-2.0-flash-exp",
        description="AI model used for customization"
    )

    # Cache info
    from_cache: bool = Field(
        default=False,
        description="Whether this result came from semantic cache"
    )

    cache_similarity: Optional[float] = Field(
        None,
        description="Similarity score if from cache (0-1)"
    )


class CustomizationRequest(BaseModel):
    """
    Request to customize a resume for a job.

    Input to the customization system.
    """

    job_description: JobDescription = Field(
        ...,
        description="Job to customize for"
    )

    # Customization preferences
    max_experiences: Optional[int] = Field(
        None,
        description="Max number of experiences to include"
    )

    max_projects: Optional[int] = Field(
        None,
        description="Max number of projects to include"
    )

    max_bullet_points_per_experience: Optional[int] = Field(
        None,
        description="Max bullets per experience"
    )

    emphasize_skills: Optional[List[str]] = Field(
        None,
        description="Skills to emphasize (user override)"
    )

    exclude_experiences: Optional[List[str]] = Field(
        None,
        description="Experience IDs to exclude (user override)"
    )

    # Flags
    use_cache: bool = Field(
        default=True,
        description="Whether to use semantic cache"
    )

    force_regenerate: bool = Field(
        default=False,
        description="Force regeneration even if cache hit"
    )

    output_format: str = Field(
        default="latex",
        description="Output format (latex, json, pdf)"
    )


class MatchAnalysis(BaseModel):
    """
    Detailed analysis of resume-job match.

    Used for debugging and showing users why certain
    content was selected/excluded.
    """

    # Keyword analysis
    matched_keywords: List[str] = Field(
        default_factory=list,
        description="Keywords present in both resume and job"
    )

    missing_keywords: List[str] = Field(
        default_factory=list,
        description="Job keywords not in resume"
    )

    extra_keywords: List[str] = Field(
        default_factory=list,
        description="Resume keywords not in job"
    )

    # Gap analysis
    skill_gaps: List[str] = Field(
        default_factory=list,
        description="Required skills candidate doesn't have"
    )

    experience_gaps: List[str] = Field(
        default_factory=list,
        description="Required experience types candidate lacks"
    )

    # Strengths
    strong_matches: List[str] = Field(
        default_factory=list,
        description="Areas where candidate is strong match"
    )

    # Recommendations
    recommendations: List[str] = Field(
        default_factory=list,
        description="Suggestions for improving match"
    )

    # Overall assessment
    fit_level: str = Field(
        default="medium",
        description="Overall fit level",
        examples=["poor", "medium", "good", "excellent"]
    )

    confidence: float = Field(
        default=0.5,
        ge=0.0,
        le=1.0,
        description="Confidence in analysis (0-1)"
    )
