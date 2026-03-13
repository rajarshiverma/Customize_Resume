"""
Prompt templates for AI-powered resume customization.

Contains system prompts and user prompts for:
- Job description parsing
- Resume customization
- Content selection
- Match analysis
"""

from typing import Dict, Any


# System prompt for job parsing
JOB_PARSER_SYSTEM_PROMPT = """You are an expert HR analyst and job description parser.
Your task is to extract structured information from job descriptions.

Extract:
1. Required technical skills (must-have)
2. Preferred skills (nice-to-have)
3. Domain knowledge areas
4. Years of experience required
5. Experience level (entry/junior/mid/senior/staff/principal/lead/director)
6. Key responsibilities
7. All important keywords for semantic matching

Be thorough and precise. Extract exact technologies, frameworks, and tools mentioned."""


# System prompt for resume customization
RESUME_CUSTOMIZER_SYSTEM_PROMPT = """You are an expert resume consultant and ATS (Applicant Tracking System) specialist.

Your task: Customize a resume to maximize match with a specific job description while maintaining truthfulness.

Guidelines:
1. NEVER fabricate or exaggerate - only reorder, rephrase, and emphasize existing achievements
2. Prioritize experiences and projects most relevant to the job
3. Reorder bullet points to highlight matching skills first
4. Use keywords from job description where appropriate
5. Customize the profile summary to emphasize relevant experience
6. Select achievements that demonstrate required skills
7. Consider both technical skills AND domain expertise
8. Aim for 70%+ keyword match with job requirements

Selection criteria:
- Include experiences/projects with strong keyword overlap
- Prioritize recent and relevant work
- Balance technical depth with breadth
- Ensure resume stays concise (1-2 pages)

Provide clear reasoning for each decision."""


# Template for job parsing
def get_job_parse_prompt(job_description: str) -> str:
    """
    Generate prompt for parsing job description.

    Args:
        job_description: Raw job description text

    Returns:
        Formatted prompt
    """
    return f"""Parse this job description and extract structured requirements:

JOB DESCRIPTION:
{job_description}

Extract:
1. Required skills (must-have technical skills)
2. Preferred skills (nice-to-have)
3. Domain knowledge (ML, DevOps, Cloud, etc.)
4. Years of experience required
5. Experience level
6. Key responsibilities
7. All important keywords

Return structured JSON matching the ParsedRequirements schema."""


# Template for resume customization
def get_customization_prompt(
    resume_json: Dict[str, Any],
    job_requirements: Dict[str, Any],
    preferences: Dict[str, Any]
) -> str:
    """
    Generate prompt for resume customization.

    Args:
        resume_json: Master resume as JSON
        job_requirements: Parsed job requirements
        preferences: Customization preferences (max_experiences, etc.)

    Returns:
        Formatted prompt
    """
    return f"""Customize this resume for the target job.

TARGET JOB REQUIREMENTS:
{format_job_requirements(job_requirements)}

MASTER RESUME:
{format_resume_summary(resume_json)}

CUSTOMIZATION PREFERENCES:
- Max experiences: {preferences.get('max_experiences', 4)}
- Max projects: {preferences.get('max_projects', 3)}
- Max bullets per experience: {preferences.get('max_bullet_points_per_experience', 5)}

TASK:
1. Analyze match between resume and job requirements
2. Select most relevant experiences (prioritize keyword match + recency)
3. Select most relevant projects
4. For each experience, select most impactful bullet points
5. Reorder skills to highlight job-relevant ones first
6. Create a customized profile summary emphasizing relevant expertise

IMPORTANT:
- Do NOT fabricate or exaggerate
- Only reorder, emphasize, and select from existing content
- Aim for 70%+ keyword match with job requirements
- Provide reasoning for each major decision
- Score each selection (0-1 for relevance)

Return structured JSON matching the CustomizationResult schema with all selections and reasoning."""


def format_job_requirements(requirements: Dict[str, Any]) -> str:
    """Format job requirements for prompt."""
    lines = []

    if 'required_skills' in requirements and requirements['required_skills']:
        lines.append(f"REQUIRED SKILLS: {', '.join(requirements['required_skills'])}")

    if 'preferred_skills' in requirements and requirements['preferred_skills']:
        lines.append(f"PREFERRED SKILLS: {', '.join(requirements['preferred_skills'])}")

    if 'domain_knowledge' in requirements and requirements['domain_knowledge']:
        lines.append(f"DOMAIN EXPERTISE: {', '.join(requirements['domain_knowledge'])}")

    if 'years_experience' in requirements and requirements['years_experience']:
        lines.append(f"YEARS REQUIRED: {requirements['years_experience']}+")

    if 'experience_level' in requirements and requirements['experience_level']:
        lines.append(f"LEVEL: {requirements['experience_level']}")

    if 'key_responsibilities' in requirements and requirements['key_responsibilities']:
        lines.append(f"\nKEY RESPONSIBILITIES:")
        for resp in requirements['key_responsibilities']:
            lines.append(f"  - {resp}")

    return "\n".join(lines)


def format_resume_summary(resume: Dict[str, Any]) -> str:
    """Format resume summary for prompt."""
    lines = []

    # Personal info
    if 'personal_info' in resume:
        pi = resume['personal_info']
        lines.append(f"NAME: {pi.get('name', 'Unknown')}")
        lines.append(f"TITLE: {pi.get('title', 'Unknown')}")
        lines.append(f"SUMMARY: {pi.get('summary', '')[:200]}...")

    # Experiences
    if 'experiences' in resume:
        lines.append(f"\nEXPERIENCES ({len(resume['experiences'])}):")
        for i, exp in enumerate(resume['experiences'][:5], 1):  # Show first 5
            lines.append(f"  {i}. {exp['title']} at {exp['company']}")
            lines.append(f"     ({len(exp.get('bullet_points', []))} achievements)")
            if exp.get('keywords'):
                lines.append(f"     Keywords: {', '.join(exp['keywords'][:10])}")

    # Projects
    if 'projects' in resume:
        lines.append(f"\nPROJECTS ({len(resume['projects'])}):")
        for i, proj in enumerate(resume['projects'], 1):
            lines.append(f"  {i}. {proj['name']}")
            if proj.get('technologies'):
                lines.append(f"     Tech: {', '.join(proj['technologies'])}")

    # Skills
    if 'skills' in resume:
        lines.append(f"\nSKILLS:")
        for cat in resume['skills']:
            skill_names = [s['name'] for s in cat['skills']]
            lines.append(f"  {cat['category']}: {', '.join(skill_names[:15])}")

    return "\n".join(lines)


# Template for match analysis
MATCH_ANALYZER_SYSTEM_PROMPT = """You are a career advisor specializing in resume-job matching.

Analyze how well a resume matches a job description.

Provide:
1. Overall fit level (poor/medium/good/excellent)
2. Matched keywords (present in both)
3. Missing keywords (in job but not resume)
4. Skill gaps (critical missing skills)
5. Experience gaps (missing experience types)
6. Strong matches (candidate's strengths for this role)
7. Recommendations (how to improve match)

Be honest and constructive. Help the candidate understand their fit."""


def get_match_analysis_prompt(
    resume_json: Dict[str, Any],
    job_requirements: Dict[str, Any]
) -> str:
    """
    Generate prompt for match analysis.

    Args:
        resume_json: Resume data
        job_requirements: Job requirements

    Returns:
        Formatted prompt
    """
    return f"""Analyze how well this resume matches the job requirements.

JOB REQUIREMENTS:
{format_job_requirements(job_requirements)}

CANDIDATE RESUME:
{format_resume_summary(resume_json)}

ANALYZE:
1. Keyword match (which job keywords are in resume?)
2. Missing skills (critical gaps)
3. Experience match (do they have required experience level/type?)
4. Strong points (what makes them a good fit?)
5. Overall fit level (poor/medium/good/excellent)
6. Recommendations (how to improve chances)

Return structured JSON matching the MatchAnalysis schema."""


# Template for profile summary generation
def get_summary_generation_prompt(
    original_summary: str,
    job_title: str,
    job_requirements: Dict[str, Any],
    candidate_strengths: list[str]
) -> str:
    """
    Generate prompt for customized profile summary.

    Args:
        original_summary: Original resume summary
        job_title: Target job title
        job_requirements: Job requirements
        candidate_strengths: Key strengths to highlight

    Returns:
        Formatted prompt
    """
    return f"""Create a customized profile summary for this job application.

TARGET JOB: {job_title}

KEY JOB REQUIREMENTS:
{format_job_requirements(job_requirements)}

CANDIDATE STRENGTHS TO HIGHLIGHT:
{chr(10).join(f'- {s}' for s in candidate_strengths)}

ORIGINAL SUMMARY:
{original_summary}

CREATE a new 2-3 sentence profile summary that:
1. Leads with most relevant experience/expertise for THIS job
2. Incorporates key job keywords naturally
3. Highlights the candidate's strongest matching qualifications
4. Maintains truthfulness (don't exaggerate)
5. Sounds professional and confident

Return ONLY the new summary text, no explanation."""
