"""
Configuration management for Resume Customization System.

This module handles all application settings including:
- AI provider credentials
- Semantic cache configuration
- LaTeX compilation settings
- File paths and directories
- Feature flags
"""

from pathlib import Path
from typing import Optional
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
import os


class SemanticCacheConfig(BaseSettings):
    """
    Configuration for the semantic cache system.

    The semantic cache uses vector embeddings to find similar job descriptions
    and reuse previously generated resumes, saving time and API costs.
    """

    # Enable/disable semantic caching
    enabled: bool = Field(
        default=True,
        description="Enable semantic caching for faster resume generation"
    )

    # Similarity threshold (0.0 to 1.0)
    # Higher = stricter matching, fewer cache hits
    # Lower = looser matching, more cache hits
    similarity_threshold: float = Field(
        default=0.85,
        ge=0.0,
        le=1.0,
        description="Minimum similarity score (0-1) to consider a cache hit"
    )

    # Sentence transformer model name
    embedding_model: str = Field(
        default="all-MiniLM-L6-v2",
        description="Sentence-transformers model for generating embeddings"
    )

    # Cache size limit in megabytes
    max_cache_size_mb: int = Field(
        default=1000,
        gt=0,
        description="Maximum cache size in MB before cleanup"
    )

    # Cache time-to-live in days
    cache_ttl_days: int = Field(
        default=90,
        gt=0,
        description="Days before cache entries expire"
    )

    # Cache database path (relative to project root)
    cache_db_path: str = Field(
        default="data/cache/semantic_cache.db",
        description="Path to SQLite cache database"
    )

    model_config = SettingsConfigDict(
        env_prefix="CACHE_",
        env_file=".env",
        env_file_encoding="utf-8"
    )


class AIProviderConfig(BaseSettings):
    """
    Configuration for AI providers (Gemini, Claude, OpenAI).

    The system supports multiple AI providers for flexibility.
    Gemini is the primary provider, with Claude and OpenAI as alternatives.
    """

    # Primary provider: gemini, claude, or openai
    primary_provider: str = Field(
        default="gemini",
        description="Primary AI provider to use"
    )

    # API Keys (loaded from environment variables)
    gemini_api_key: Optional[str] = Field(
        default=None,
        description="Google Gemini API key"
    )

    claude_api_key: Optional[str] = Field(
        default=None,
        description="Anthropic Claude API key"
    )

    openai_api_key: Optional[str] = Field(
        default=None,
        description="OpenAI API key"
    )

    # Model names
    gemini_model: str = Field(
        default="gemini-2.0-flash-exp",
        description="Gemini model to use"
    )

    claude_model: str = Field(
        default="claude-3-5-sonnet-20241022",
        description="Claude model to use"
    )

    openai_model: str = Field(
        default="gpt-4o",
        description="OpenAI model to use"
    )

    # Request settings
    max_retries: int = Field(
        default=3,
        ge=1,
        description="Maximum retry attempts for failed API calls"
    )

    timeout_seconds: int = Field(
        default=120,
        gt=0,
        description="API request timeout in seconds"
    )

    model_config = SettingsConfigDict(
        env_prefix="AI_",
        env_file=".env",
        env_file_encoding="utf-8"
    )


class LaTeXConfig(BaseSettings):
    """
    Configuration for LaTeX template system and PDF compilation.
    """

    # LaTeX compiler command (pdflatex, xelatex, lualatex)
    compiler: str = Field(
        default="pdflatex",
        description="LaTeX compiler to use"
    )

    # Number of compilation passes
    compile_passes: int = Field(
        default=2,
        ge=1,
        le=3,
        description="Number of LaTeX compilation passes"
    )

    # Template directory
    template_dir: str = Field(
        default="data/templates",
        description="Directory containing LaTeX templates"
    )

    # Default template name
    default_template: str = Field(
        default="modern_professional.tex",
        description="Default LaTeX template to use"
    )

    # Keep intermediate files (.aux, .log, etc.)
    keep_intermediate: bool = Field(
        default=False,
        description="Keep intermediate LaTeX compilation files"
    )

    model_config = SettingsConfigDict(
        env_prefix="LATEX_",
        env_file=".env",
        env_file_encoding="utf-8"
    )


class PathConfig(BaseSettings):
    """
    Configuration for file paths and directories.
    """

    # Base data directory
    data_dir: Path = Field(
        default=Path("data"),
        description="Base directory for all data files"
    )

    # Resume files
    resumes_dir: Path = Field(
        default=Path("data/resumes"),
        description="Directory for resume JSON files"
    )

    master_resume_path: Path = Field(
        default=Path("data/resumes/master_resume.json"),
        description="Path to master resume file"
    )

    # Job descriptions
    jobs_dir: Path = Field(
        default=Path("data/jobs"),
        description="Directory for job description files"
    )

    # Output files (customized resumes)
    outputs_dir: Path = Field(
        default=Path("data/outputs"),
        description="Directory for generated resume outputs"
    )

    # Cache directory
    cache_dir: Path = Field(
        default=Path("data/cache"),
        description="Directory for cache database"
    )

    # Templates
    templates_dir: Path = Field(
        default=Path("data/templates"),
        description="Directory for LaTeX templates"
    )

    # Logs
    logs_dir: Path = Field(
        default=Path("logs"),
        description="Directory for log files"
    )

    model_config = SettingsConfigDict(
        env_prefix="PATH_",
        env_file=".env",
        env_file_encoding="utf-8"
    )

    @field_validator('*', mode='before')
    @classmethod
    def ensure_path(cls, v):
        """Convert strings to Path objects."""
        if isinstance(v, str):
            return Path(v)
        return v

    def create_directories(self):
        """Create all configured directories if they don't exist."""
        for field_name in self.model_fields:
            path = getattr(self, field_name)
            if isinstance(path, Path) and not path.suffix:  # It's a directory
                path.mkdir(parents=True, exist_ok=True)


class CustomizationConfig(BaseSettings):
    """
    Configuration for resume customization logic.
    """

    # Scoring weights (must sum to ~1.0)
    keyword_match_weight: float = Field(
        default=0.4,
        ge=0.0,
        le=1.0,
        description="Weight for keyword matching in scoring"
    )

    experience_relevance_weight: float = Field(
        default=0.35,
        ge=0.0,
        le=1.0,
        description="Weight for experience relevance in scoring"
    )

    skills_match_weight: float = Field(
        default=0.25,
        ge=0.0,
        le=1.0,
        description="Weight for skills matching in scoring"
    )

    # Selection thresholds
    min_experience_score: float = Field(
        default=0.6,
        ge=0.0,
        le=1.0,
        description="Minimum score to include an experience entry"
    )

    min_project_score: float = Field(
        default=0.5,
        ge=0.0,
        le=1.0,
        description="Minimum score to include a project"
    )

    # Limits
    max_experiences: int = Field(
        default=4,
        ge=1,
        description="Maximum number of experience entries to include"
    )

    max_projects: int = Field(
        default=3,
        ge=0,
        description="Maximum number of projects to include"
    )

    max_bullet_points: int = Field(
        default=5,
        ge=2,
        description="Maximum bullet points per experience"
    )

    model_config = SettingsConfigDict(
        env_prefix="CUSTOM_",
        env_file=".env",
        env_file_encoding="utf-8"
    )


class AppConfig(BaseSettings):
    """
    Main application configuration that combines all sub-configurations.

    This is the single source of truth for all application settings.
    """

    # Application metadata
    app_name: str = Field(
        default="Resume Customization System",
        description="Application name"
    )

    version: str = Field(
        default="1.0.0",
        description="Application version"
    )

    debug: bool = Field(
        default=False,
        description="Enable debug mode"
    )

    # Sub-configurations
    semantic_cache: SemanticCacheConfig = Field(
        default_factory=SemanticCacheConfig
    )

    ai_provider: AIProviderConfig = Field(
        default_factory=AIProviderConfig
    )

    latex: LaTeXConfig = Field(
        default_factory=LaTeXConfig
    )

    paths: PathConfig = Field(
        default_factory=PathConfig
    )

    customization: CustomizationConfig = Field(
        default_factory=CustomizationConfig
    )

    model_config = SettingsConfigDict(
        env_prefix="APP_",
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False
    )

    def initialize(self):
        """
        Initialize the application configuration.

        This method:
        1. Creates all required directories
        2. Validates that required files exist
        3. Performs any necessary setup
        """
        # Create directories
        self.paths.create_directories()

        # Validate API keys if not in debug mode
        if not self.debug:
            primary = self.ai_provider.primary_provider
            if primary == "gemini" and not self.ai_provider.gemini_api_key:
                raise ValueError("Gemini API key is required but not set")
            elif primary == "claude" and not self.ai_provider.claude_api_key:
                raise ValueError("Claude API key is required but not set")
            elif primary == "openai" and not self.ai_provider.openai_api_key:
                raise ValueError("OpenAI API key is required but not set")


# Global configuration instance
_config: Optional[AppConfig] = None


def get_config() -> AppConfig:
    """
    Get the global configuration instance (singleton pattern).

    Returns:
        AppConfig: The application configuration
    """
    global _config
    if _config is None:
        _config = AppConfig()
        _config.initialize()
    return _config


def reload_config() -> AppConfig:
    """
    Reload the configuration from environment and files.

    Useful for testing or when configuration changes.

    Returns:
        AppConfig: The reloaded application configuration
    """
    global _config
    _config = AppConfig()
    _config.initialize()
    return _config
