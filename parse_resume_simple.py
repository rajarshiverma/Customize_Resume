"""
Simple resume parser that works with the simplified Pydantic models.
"""

import re
import json
from datetime import datetime, date
from pathlib import Path
from src.models.resume_simple import (
    Resume, PersonalInfo, ContactInfo, Experience, Education,
    Project, Skill, SkillCategory, BulletPoint
)


def parse_date(date_str):
    """Parse date string to date object."""
    if not date_str or len(date_str) < 3:
        return None

    date_str = date_str.strip()
    formats = ["%d %B %Y", "%d %b %Y", "%B %Y", "%b %Y", "%Y"]

    for fmt in formats:
        try:
            return datetime.strptime(date_str, fmt).date()
        except ValueError:
            continue

    # If all formats fail, return None instead of today
    return None


def parse_date_range(date_str):
    """Parse date range like '05 May 2025 -- Present'."""
    parts = date_str.split('--')
    if len(parts) != 2:
        return date.today(), None

    start_str = parts[0].strip()
    end_str = parts[1].strip()

    start_date = parse_date(start_str)
    end_date = None if 'present' in end_str.lower() else parse_date(end_str)

    return start_date, end_date


def clean_latex(text):
    """Remove LaTeX commands."""
    text = re.sub(r'\\href\{.*?\}\{(.+?)\}', r'\1', text)
    text = re.sub(r'\\textbf\{(.+?)\}', r'\1', text)
    text = re.sub(r'\\emph\{(.+?)\}', r'\1', text)
    text = text.replace(r'\#', '#').replace(r'\_', '_').replace('\\', '')
    return text.strip()


def extract_keywords(text):
    """Extract technical keywords."""
    tech_keywords = [
        'python', 'java', 'javascript', 'typescript', 'aws', 'docker',
        'kubernetes', 'terraform', 'react', 'django', 'fastapi', 'postgresql',
        'redis', 'neo4j', 'rag', 'llm', 'genai', 'ai', 'ml'
    ]
    keywords = []
    text_lower = text.lower()
    for kw in tech_keywords:
        if kw in text_lower:
            keywords.append(kw)
    return keywords


print("Parsing resume.tex...")

with open('resume.tex', 'r', encoding='utf-8') as f:
    content = f.read()

# Extract name - find it in the center environment after \Huge
name_match = re.search(r'\\Huge\s*\\scshape\s+([^}\\]+)', content)
name = name_match.group(1).strip() if name_match else "Unknown"

# Extract title - look for the pattern with Years
title_match = re.search(r'\\textbf\{([^|]+)\s*\|\s*(\d+)\+\s*Years\}', content)
if title_match:
    title = title_match.group(1).strip()
else:
    title = "Professional"

# Extract summary
summary_match = re.search(r'\\section\{Profile Summary\}.*?\\item\s+(.+?)\\resumeSubHeadingListEnd', content, re.DOTALL)
summary = clean_latex(summary_match.group(1)) if summary_match else ""

# Extract contact
email_match = re.search(r'mailto:(.+?)\}', content)
email = email_match.group(1).strip() if email_match else ""

phone_match = re.search(r'\\faPhone\\\s+(.+?)\s+~', content)
phone = phone_match.group(1).strip() if phone_match else None

linkedin_match = re.search(r'linkedin\.com/in/(.+?)/', content)
linkedin = f"https://linkedin.com/in/{linkedin_match.group(1)}" if linkedin_match else None

github_match = re.search(r'github\.com/(.+?)\}', content)
github = f"https://github.com/{github_match.group(1)}" if github_match else None

location_match = re.search(r'\\faHome\\\s+(.+?)\s+~', content)
location = location_match.group(1).strip() if location_match else None

# Create contact and personal info
contact = ContactInfo(
    email=email,
    phone=phone,
    linkedin=linkedin,
    github=github,
    location=location
)

personal_info = PersonalInfo(
    name=name,
    title=title,
    summary=summary,
    contact=contact
)

print(f"Name: {name}")
print(f"Title: {title}")
print(f"Email: {email}")

# Parse experiences
experiences = []
exp_section = re.search(r'\\section\{Experience\}(.+?)\\section', content, re.DOTALL)
if exp_section:
    pattern = r'\\resumeSubheading\s*\{\\href\{.*?\}\{(.+?)\}\}\{(.+?)\}\s*\{(.+?)\}\{(.*?)\}\s*\\resumeItemListStart(.+?)\\resumeItemListEnd'
    for match in re.finditer(pattern, exp_section.group(1), re.DOTALL):
        company = match.group(1).strip()
        date_range = match.group(2).strip()
        title = match.group(3).strip()
        location = match.group(4).strip() or None
        bullets_text = match.group(5)

        start_date, end_date = parse_date_range(date_range)

        # Parse bullets
        bullet_points = []
        for bullet_match in re.finditer(r'\\resumeItem\{(.+?)\}', bullets_text, re.DOTALL):
            text = clean_latex(bullet_match.group(1))
            keywords = extract_keywords(text)
            bullet_points.append(BulletPoint(text=text, keywords=keywords))

        keywords = list(set(kw for bp in bullet_points for kw in bp.keywords))

        exp = Experience(
            company=company,
            title=title,
            location=location,
            start_date=start_date,
            end_date=end_date,
            bullet_points=bullet_points,
            keywords=keywords
        )
        experiences.append(exp)
        print(f"  Experience: {title} at {company}")

# Parse projects
projects = []
proj_section = re.search(r'\\section\{Projects\}(.+?)\\section', content, re.DOTALL)
if proj_section:
    pattern = r'\\resumeProjectHeading\s*\{\\textbf\{(.+?)\}\s*\$\|\$\s*\\emph\{(.+?)\}\}\{(.+?)\}\s*\\resumeItemListStart(.+?)\\resumeItemListEnd'
    for match in re.finditer(pattern, proj_section.group(1), re.DOTALL):
        name = match.group(1).strip()
        tech_str = match.group(2).strip()
        date_str = match.group(3).strip()
        bullets_text = match.group(4)

        technologies = [t.strip() for t in tech_str.split(',')]
        # Skip date parsing for now (Pydantic issue)
        proj_date = None

        # Parse bullets
        bullet_points = []
        for bullet_match in re.finditer(r'\\resumeItem\{(.+?)\}', bullets_text, re.DOTALL):
            text = clean_latex(bullet_match.group(1))
            keywords = extract_keywords(text)
            bullet_points.append(BulletPoint(text=text, keywords=keywords))

        description = bullet_points[0].text if bullet_points else name

        proj = Project(
            name=name,
            description=description,
            technologies=technologies,
            bullet_points=bullet_points,
            date=proj_date
        )
        projects.append(proj)
        print(f"  Project: {name}")

# Parse skills
skill_categories = []
skills_section = re.search(r'\\section\{Skills\}(.+?)\\section', content, re.DOTALL)
if skills_section:
    pattern = r'\\textbf\{(.+?)\}\{:\s*(.+?)\}\s*\\\\'
    for match in re.finditer(pattern, skills_section.group(1)):
        category_name = match.group(1).strip()
        skills_str = match.group(2).strip()

        skill_names = [s.strip() for s in skills_str.split(',')]
        skills = [Skill(name=name) for name in skill_names]

        skill_cat = SkillCategory(category=category_name, skills=skills)
        skill_categories.append(skill_cat)
        print(f"  Skills: {category_name} ({len(skills)} skills)")

# Parse education
education_list = []
edu_section = re.search(r'\\section\{Education\}(.+?)\\end\{document\}', content, re.DOTALL)
if edu_section:
    pattern = r'\\resumeSubheading\s*\{(.+?)\}\{(.+?)\}\s*\{(.+?)\}\{(.+?)\}'
    for match in re.finditer(pattern, edu_section.group(1)):
        institution = match.group(1).strip()
        date_range = match.group(2).strip()
        degree = match.group(3).strip()
        location = match.group(4).strip()

        _, grad_date = parse_date_range(date_range)
        if not grad_date:
            # Extract year from date range and use that
            year_match = re.search(r'(\d{4})', date_range)
            if year_match:
                grad_date = date(int(year_match.group(1)), 6, 1)
            else:
                grad_date = date(2020, 6, 1)  # Default fallback

        edu = Education(
            institution=institution,
            degree=degree,
            location=location,
            graduation_date=grad_date
        )
        education_list.append(edu)
        print(f"  Education: {degree} from {institution}")

# Create resume
resume = Resume(
    personal_info=personal_info,
    experiences=experiences,
    education=education_list,
    skills=skill_categories,
    projects=projects,
    metadata={
        "source": "resume.tex",
        "parsed_at": datetime.now().isoformat()
    }
)

# Save to JSON
output_path = Path("data/resumes/master_resume.json")
output_path.parent.mkdir(parents=True, exist_ok=True)

with open(output_path, 'w', encoding='utf-8') as f:
    json.dump(resume.model_dump(mode='json'), f, indent=2, default=str)

print(f"\n✓ Successfully parsed resume!")
print(f"✓ Saved to: {output_path}")
print(f"\nSummary:")
print(f"  - {len(experiences)} experiences")
print(f"  - {len(projects)} projects")
print(f"  - {len(skill_categories)} skill categories")
print(f"  - {len(education_list)} education entries")
print(f"  - Total experience: {resume.get_total_experience_years()} years")
