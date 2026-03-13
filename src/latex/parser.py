"""
LaTeX resume parser.

Extracts structured data from LaTeX resume files.
Specifically designed for Jake Gutierrez template format.
"""

import re
from datetime import datetime, date
from typing import List, Dict, Any, Optional
from pathlib import Path

from src.models.resume import (
    Resume,
    PersonalInfo,
    ContactInfo,
    Experience,
    Education,
    Project,
    Skill,
    SkillCategory,
    BulletPoint
)
from src.utils.logging import get_logger

logger = get_logger(__name__)


class LaTeXParser:
    """
    Parse LaTeX resume files into structured Resume objects.

    Supports Jake Gutierrez style templates with standard sections.
    """

    def __init__(self):
        """Initialize the parser."""
        self.current_section = None

    def parse_file(self, file_path: Path) -> Resume:
        """
        Parse a LaTeX resume file.

        Args:
            file_path: Path to .tex file

        Returns:
            Resume object with parsed data
        """
        logger.info(f"Parsing LaTeX resume: {file_path}")

        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()

        # Extract sections
        personal_info = self._parse_personal_info(content)
        experiences = self._parse_experiences(content)
        projects = self._parse_projects(content)
        skills = self._parse_skills(content)
        education = self._parse_education(content)

        resume = Resume(
            personal_info=personal_info,
            experiences=experiences,
            education=education,
            skills=skills,
            projects=projects,
            certifications=[],
            metadata={
                "source_file": str(file_path),
                "parsed_at": datetime.now().isoformat()
            }
        )

        logger.info(f"Parsed resume: {len(experiences)} experiences, {len(projects)} projects, {len(skills)} skill categories")
        return resume

    def _parse_personal_info(self, content: str) -> PersonalInfo:
        """Extract personal information from header."""
        # Extract name
        name_match = re.search(r'\\Huge\\scshape\s+(.+?)\\\\', content)
        name = name_match.group(1).strip() if name_match else "Unknown"

        # Extract title/subtitle
        title_match = re.search(r'\\textbf\{(.+?)\}.*?Years', content)
        title = title_match.group(1).strip() if title_match else "Professional"

        # Extract profile summary
        summary_match = re.search(r'\\section\{Profile Summary\}.*?\\item\s+(.+?)\\resumeSubHeadingListEnd', content, re.DOTALL)
        summary = summary_match.group(1).strip() if summary_match else ""

        # Extract contact info
        email_match = re.search(r'mailto:(.+?)\}', content)
        email = email_match.group(1).strip() if email_match else ""

        phone_match = re.search(r'\\faPhone\\\s+(.+?)\s+~', content)
        phone = phone_match.group(1).strip() if phone_match else None

        linkedin_match = re.search(r'linkedin\.com/in/(.+?)/?\}', content)
        linkedin = f"https://linkedin.com/in/{linkedin_match.group(1)}" if linkedin_match else None

        github_match = re.search(r'github\.com/(.+?)\}', content)
        github = f"https://github.com/{github_match.group(1)}" if github_match else None

        website_match = re.search(r'\{(.+?vercel\.app.*?)\}', content)
        website = website_match.group(1) if website_match else None

        location_match = re.search(r'\\faHome\\\s+(.+?)\s+~', content)
        location = location_match.group(1).strip() if location_match else None

        contact = ContactInfo(
            email=email,
            phone=phone,
            linkedin=linkedin,
            github=github,
            website=website,
            location=location
        )

        return PersonalInfo(
            name=name,
            title=title,
            summary=summary,
            contact=contact
        )

    def _parse_experiences(self, content: str) -> List[Experience]:
        """Extract work experience entries."""
        experiences = []

        # Find experience section
        exp_section = re.search(r'\\section\{Experience\}(.+?)\\section', content, re.DOTALL)
        if not exp_section:
            return experiences

        exp_content = exp_section.group(1)

        # Find all resumeSubheading blocks
        pattern = r'\\resumeSubheading\s*\{\\href\{.*?\}\{(.+?)\}\}\{(.+?)\}\s*\{(.+?)\}\{(.*?)\}\s*\\resumeItemListStart(.+?)\\resumeItemListEnd'
        matches = re.finditer(pattern, exp_content, re.DOTALL)

        for match in matches:
            company = match.group(1).strip()
            date_range = match.group(2).strip()
            title = match.group(3).strip()
            location = match.group(4).strip() or None
            bullets_text = match.group(5)

            # Parse dates
            start_date, end_date = self._parse_date_range(date_range)

            # Parse bullet points
            bullet_points = self._parse_bullet_points(bullets_text)

            # Extract keywords from bullets
            keywords = self._extract_keywords_from_bullets(bullet_points)

            experience = Experience(
                company=company,
                title=title,
                location=location,
                start_date=start_date,
                end_date=end_date,
                bullet_points=bullet_points,
                keywords=keywords
            )
            experiences.append(experience)

        return experiences

    def _parse_projects(self, content: str) -> List[Project]:
        """Extract project entries."""
        projects = []

        # Find projects section
        proj_section = re.search(r'\\section\{Projects\}(.+?)\\section', content, re.DOTALL)
        if not proj_section:
            return projects

        proj_content = proj_section.group(1)

        # Find all resumeProjectHeading blocks
        pattern = r'\\resumeProjectHeading\s*\{\\textbf\{(.+?)\}\s*\$\|\$\s*\\emph\{(.+?)\}\}\{(.+?)\}\s*\\resumeItemListStart(.+?)\\resumeItemListEnd'
        matches = re.finditer(pattern, proj_content, re.DOTALL)

        for match in matches:
            name = match.group(1).strip()
            technologies_str = match.group(2).strip()
            date_str = match.group(3).strip()
            bullets_text = match.group(4)

            # Parse technologies
            technologies = [t.strip() for t in technologies_str.split(',')]

            # Parse date
            project_date = self._parse_single_date(date_str)

            # Parse bullet points
            bullet_points = self._parse_bullet_points(bullets_text)

            # Create description from first bullet or name
            description = bullet_points[0].text if bullet_points else name

            project = Project(
                name=name,
                description=description,
                technologies=technologies,
                bullet_points=bullet_points,
                date=project_date
            )
            projects.append(project)

        return projects

    def _parse_skills(self, content: str) -> List[SkillCategory]:
        """Extract skills grouped by category."""
        skill_categories = []

        # Find skills section
        skills_section = re.search(r'\\section\{Skills\}(.+?)\\section', content, re.DOTALL)
        if not skills_section:
            return skill_categories

        skills_content = skills_section.group(1)

        # Find all skill categories
        pattern = r'\\textbf\{(.+?)\}\{:\s*(.+?)\}\s*\\\\'
        matches = re.finditer(pattern, skills_content)

        for match in matches:
            category_name = match.group(1).strip()
            skills_str = match.group(2).strip()

            # Split skills by comma
            skill_names = [s.strip() for s in skills_str.split(',')]

            # Create Skill objects
            skills = [
                Skill(name=name, level="intermediate")
                for name in skill_names
            ]

            skill_category = SkillCategory(
                category=category_name,
                skills=skills
            )
            skill_categories.append(skill_category)

        return skill_categories

    def _parse_education(self, content: str) -> List[Education]:
        """Extract education entries."""
        education_list = []

        # Find education section
        edu_section = re.search(r'\\section\{Education\}(.+?)\\end\{document\}', content, re.DOTALL)
        if not edu_section:
            return education_list

        edu_content = edu_section.group(1)

        # Find resumeSubheading for education
        pattern = r'\\resumeSubheading\s*\{(.+?)\}\{(.+?)\}\s*\{(.+?)\}\{(.+?)\}'
        matches = re.finditer(pattern, edu_content)

        for match in matches:
            institution = match.group(1).strip()
            date_range = match.group(2).strip()
            degree = match.group(3).strip()
            location = match.group(4).strip()

            # Parse graduation date (use end date from range)
            _, grad_date = self._parse_date_range(date_range)
            if not grad_date:
                grad_date = date.today()

            education = Education(
                institution=institution,
                degree=degree,
                location=location,
                graduation_date=grad_date
            )
            education_list.append(education)

        return education_list

    def _parse_bullet_points(self, bullets_text: str) -> List[BulletPoint]:
        """Parse bullet points from resumeItem commands."""
        bullet_points = []

        # Find all \resumeItem{...}
        pattern = r'\\resumeItem\{(.+?)\}'
        matches = re.finditer(pattern, bullets_text, re.DOTALL)

        for match in matches:
            text = match.group(1).strip()
            # Clean up LaTeX commands
            text = self._clean_latex(text)

            # Extract keywords
            keywords = self._extract_keywords(text)

            bullet = BulletPoint(
                text=text,
                keywords=keywords,
                importance_score=0.7  # Default score
            )
            bullet_points.append(bullet)

        return bullet_points

    def _parse_date_range(self, date_str: str) -> tuple[date, Optional[date]]:
        """
        Parse date range like '05 May 2025 -- Present' or '21 June 2021 -- 28 Feb 2025'.

        Returns:
            (start_date, end_date) where end_date is None if 'Present'
        """
        parts = date_str.split('--')
        if len(parts) != 2:
            return date.today(), None

        start_str = parts[0].strip()
        end_str = parts[1].strip()

        # Parse start date
        start_date = self._parse_single_date(start_str)

        # Parse end date
        if 'present' in end_str.lower():
            end_date = None
        else:
            end_date = self._parse_single_date(end_str)

        return start_date, end_date

    def _parse_single_date(self, date_str: str) -> date:
        """Parse single date like '05 May 2025' or 'Dec 2025'."""
        date_str = date_str.strip()

        # Try different formats
        formats = [
            "%d %B %Y",  # 05 May 2025
            "%d %b %Y",  # 05 May 2025
            "%B %Y",     # May 2025
            "%b %Y",     # Dec 2025
            "%Y"         # 2025
        ]

        for fmt in formats:
            try:
                dt = datetime.strptime(date_str, fmt)
                return dt.date()
            except ValueError:
                continue

        # Fallback
        return date.today()

    def _clean_latex(self, text: str) -> str:
        """Remove LaTeX commands from text."""
        # Remove \href{url}{text} -> text
        text = re.sub(r'\\href\{.*?\}\{(.+?)\}', r'\1', text)
        # Remove \textbf{text} -> text
        text = re.sub(r'\\textbf\{(.+?)\}', r'\1', text)
        # Remove \emph{text} -> text
        text = re.sub(r'\\emph\{(.+?)\}', r'\1', text)
        # Remove \#
        text = text.replace(r'\#', '#')
        # Remove \_
        text = text.replace(r'\_', '_')
        # Remove remaining backslashes
        text = text.replace('\\', '')
        return text.strip()

    def _extract_keywords(self, text: str) -> List[str]:
        """Extract technical keywords from text."""
        # Common technical terms and acronyms
        tech_keywords = [
            'python', 'java', 'javascript', 'typescript', 'go', 'rust', 'c#',
            'aws', 'azure', 'gcp', 'docker', 'kubernetes', 'terraform',
            'react', 'angular', 'vue', 'django', 'flask', 'fastapi',
            'postgresql', 'mysql', 'mongodb', 'redis', 'neo4j',
            'rag', 'llm', 'genai', 'ai', 'ml', 'nlp',
            'ci/cd', 'jenkins', 'gitlab', 'github',
            'microservices', 'api', 'rest', 'graphql',
            'linux', 'devops', 'agile', 'scrum'
        ]

        keywords = []
        text_lower = text.lower()

        for keyword in tech_keywords:
            if keyword in text_lower:
                keywords.append(keyword)

        return keywords

    def _extract_keywords_from_bullets(self, bullets: List[BulletPoint]) -> List[str]:
        """Aggregate keywords from all bullet points."""
        all_keywords = set()
        for bullet in bullets:
            all_keywords.update(bullet.keywords)
        return sorted(list(all_keywords))


def parse_resume(file_path: str) -> Resume:
    """
    Convenience function to parse a resume.

    Args:
        file_path: Path to LaTeX resume file

    Returns:
        Parsed Resume object
    """
    parser = LaTeXParser()
    return parser.parse_file(Path(file_path))
