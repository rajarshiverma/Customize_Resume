"""
Main orchestrator for resume customization.

Coordinates all components:
- AI providers
- Semantic cache
- Job parsing
- Resume customization
- LaTeX generation
"""

from pathlib import Path
from typing import Optional, Dict, Any
import json

from src.config import get_config
from src.models.resume import Resume
from src.models.job_description import (
    JobDescription,
    ParsedRequirements,
    CustomizationRequest,
    CustomizationResult,
    MatchAnalysis
)
from src.providers.base_provider import create_provider, BaseAIProvider
from src.semantic_cache.cache_manager import SemanticCacheManager
from src.prompts.templates import (
    JOB_PARSER_SYSTEM_PROMPT,
    RESUME_CUSTOMIZER_SYSTEM_PROMPT,
    MATCH_ANALYZER_SYSTEM_PROMPT,
    get_job_parse_prompt,
    get_customization_prompt,
    get_match_analysis_prompt
)
from src.utils.logging import get_logger, PerformanceLogger

logger = get_logger(__name__)


class ResumeCustomizer:
    """
    Main orchestrator for resume customization workflow.

    Workflow:
    1. Load master resume
    2. Parse job description
    3. Check semantic cache
    4. If cache miss: Generate customization
    5. Save to cache
    6. Return customized resume
    """

    def __init__(
        self,
        master_resume_path: Optional[Path] = None,
        use_cache: bool = True
    ):
        """
        Initialize customizer.

        Args:
            master_resume_path: Path to master resume JSON
            use_cache: Whether to use semantic cache
        """
        self.config = get_config()

        # Load master resume
        resume_path = master_resume_path or self.config.paths.master_resume_path
        self.master_resume = self._load_master_resume(resume_path)

        # Initialize AI provider
        self.provider = self._create_provider()

        # Initialize cache
        self.use_cache = use_cache and self.config.semantic_cache.enabled
        if self.use_cache:
            self.cache = SemanticCacheManager(
                db_path=Path(self.config.semantic_cache.cache_db_path),
                similarity_threshold=self.config.semantic_cache.similarity_threshold
            )
        else:
            self.cache = None

        logger.info(f"ResumeCustomizer initialized (cache: {self.use_cache})")

    def _load_master_resume(self, path: Path) -> Resume:
        """Load master resume from JSON."""
        logger.info(f"Loading master resume: {path}")

        if not path.exists():
            raise FileNotFoundError(f"Master resume not found: {path}")

        with open(path, 'r') as f:
            data = json.load(f)

        return Resume(**data)

    def _create_provider(self) -> BaseAIProvider:
        """Create AI provider from config."""
        provider_config = self.config.ai_provider
        primary = provider_config.primary_provider

        if primary == "gemini":
            api_key = provider_config.gemini_api_key
            model = provider_config.gemini_model
        elif primary == "claude":
            api_key = provider_config.claude_api_key
            model = provider_config.claude_model
        elif primary == "openai":
            api_key = provider_config.openai_api_key
            model = provider_config.openai_model
        else:
            raise ValueError(f"Unknown provider: {primary}")

        if not api_key:
            raise ValueError(f"API key not set for {primary}")

        return create_provider(
            provider_name=primary,
            api_key=api_key,
            model=model,
            timeout=provider_config.timeout_seconds,
            max_retries=provider_config.max_retries
        )

    async def parse_job_description(self, job_desc: JobDescription) -> ParsedRequirements:
        """
        Parse job description to extract requirements.

        Args:
            job_desc: Job description

        Returns:
            Parsed requirements
        """
        logger.info(f"Parsing job: {job_desc.job_id}")

        with PerformanceLogger(logger, "Job description parsing"):
            prompt = get_job_parse_prompt(job_desc.raw_description)

            parsed = await self.provider.generate_structured(
                prompt=prompt,
                response_model=ParsedRequirements,
                system_prompt=JOB_PARSER_SYSTEM_PROMPT
            )

        logger.info(f"Parsed requirements: {len(parsed.required_skills)} required skills, {len(parsed.preferred_skills)} preferred")
        return parsed

    async def customize_resume(self, request: CustomizationRequest) -> CustomizationResult:
        """
        Customize resume for a job.

        Args:
            request: Customization request

        Returns:
            Customization result
        """
        job = request.job_description

        logger.info(f"Customizing resume for: {job.company} - {job.title}")

        # Parse job if not already parsed
        if job.parsed_requirements is None:
            job.parsed_requirements = await self.parse_job_description(job)

        # Check cache
        cached_result = None
        if self.use_cache and request.use_cache and not request.force_regenerate:
            cached_result = self.cache.get_or_find_similar(job)

        if cached_result:
            result, similarity = cached_result
            logger.info(f"Using cached result (similarity: {similarity:.2f})")
            return result

        # Generate new customization
        with PerformanceLogger(logger, "Resume customization"):
            result = await self._generate_customization(request)

        # Save to cache
        if self.use_cache:
            self.cache.add(job, result)

        return result

    async def _generate_customization(self, request: CustomizationRequest) -> CustomizationResult:
        """Generate customization using AI."""
        job = request.job_description

        # Prepare preferences
        preferences = {
            "max_experiences": request.max_experiences or self.config.customization.max_experiences,
            "max_projects": request.max_projects or self.config.customization.max_projects,
            "max_bullet_points_per_experience": request.max_bullet_points_per_experience or self.config.customization.max_bullet_points
        }

        # Create prompt
        prompt = get_customization_prompt(
            resume_json=self.master_resume.model_dump(),
            job_requirements=job.parsed_requirements.model_dump(),
            preferences=preferences
        )

        # Generate customization
        result = await self.provider.generate_structured(
            prompt=prompt,
            response_model=CustomizationResult,
            system_prompt=RESUME_CUSTOMIZER_SYSTEM_PROMPT
        )

        # Set metadata
        result.job_id = job.job_id
        result.ai_model = self.provider.model

        return result

    async def analyze_match(
        self,
        job: JobDescription
    ) -> MatchAnalysis:
        """
        Analyze how well resume matches job.

        Args:
            job: Job description

        Returns:
            Match analysis
        """
        logger.info(f"Analyzing match for: {job.company} - {job.title}")

        # Parse job if needed
        if job.parsed_requirements is None:
            job.parsed_requirements = await self.parse_job_description(job)

        # Generate analysis
        prompt = get_match_analysis_prompt(
            resume_json=self.master_resume.model_dump(),
            job_requirements=job.parsed_requirements.model_dump()
        )

        analysis = await self.provider.generate_structured(
            prompt=prompt,
            response_model=MatchAnalysis,
            system_prompt=MATCH_ANALYZER_SYSTEM_PROMPT
        )

        return analysis

    def get_customized_resume(self, result: CustomizationResult) -> Resume:
        """
        Apply customization result to master resume.

        Args:
            result: Customization result

        Returns:
            Customized resume object
        """
        # Start with master resume
        customized = self.master_resume.model_copy(deep=True)

        # Filter experiences
        selected_exp_ids = set(result.selected_experiences)
        customized.experiences = [
            exp for exp in customized.experiences
            if exp.company in selected_exp_ids or str(id(exp)) in selected_exp_ids
        ][:result.selected_experiences.__len__()]

        # Filter projects
        selected_proj_ids = set(result.selected_projects)
        customized.projects = [
            proj for proj in customized.projects
            if proj.name in selected_proj_ids or str(id(proj)) in selected_proj_ids
        ][:result.selected_projects.__len__()]

        # Apply custom summary if provided
        if result.custom_summary:
            customized.personal_info.summary = result.custom_summary

        # Reorder skills if provided
        if result.reordered_skills:
            # TODO: Implement skill reordering
            pass

        return customized

    def get_cache_stats(self) -> Optional[Dict[str, Any]]:
        """Get cache statistics."""
        if self.cache:
            return self.cache.get_stats()
        return None

    def clear_cache(self):
        """Clear semantic cache."""
        if self.cache:
            self.cache.clear()
            logger.info("Cache cleared")
