"""
LaTeX resume generator.

Generates LaTeX files from Resume objects using Jake Gutierrez template format.
"""

from pathlib import Path
from datetime import date
from typing import List, Optional

from src.models.resume import Resume, Experience, Project, Education, SkillCategory
from src.utils.logging import get_logger

logger = get_logger(__name__)


class LaTeXGenerator:
    """
    Generate LaTeX resume files from Resume objects.

    Outputs in Jake Gutierrez template format to match user's existing resume.
    """

    def __init__(self, template_path: Optional[Path] = None):
        """
        Initialize generator.

        Args:
            template_path: Path to template .tex file (optional)
        """
        self.template_path = template_path

    def generate(self, resume: Resume, output_path: Path):
        """
        Generate LaTeX resume file.

        Args:
            resume: Resume object
            output_path: Where to save .tex file
        """
        logger.info(f"Generating LaTeX resume: {output_path}")

        latex_content = self._generate_latex(resume)

        # Write to file
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(latex_content)

        logger.info(f"LaTeX file generated: {output_path}")

    def _generate_latex(self, resume: Resume) -> str:
        """Generate complete LaTeX document."""
        sections = []

        # Preamble
        sections.append(self._generate_preamble())

        # Header
        sections.append(self._generate_header(resume))

        # Profile Summary
        sections.append(self._generate_summary(resume.personal_info.summary))

        # Experience
        sections.append(self._generate_experiences(resume.experiences))

        # Projects
        if resume.projects:
            sections.append(self._generate_projects(resume.projects))

        # Skills
        sections.append(self._generate_skills(resume.skills))

        # Education
        sections.append(self._generate_education(resume.education))

        # End document
        sections.append("\\end{document}")

        return "\n\n".join(sections)

    def _generate_preamble(self) -> str:
        """Generate LaTeX preamble (packages, settings, commands)."""
        return r"""%-------------------------
% Resume in Latex
% Author : Jake Gutierrez
% Modified for Senior GenAI / Platform Profile
%------------------------

\documentclass[letterpaper,11pt]{article}

\usepackage{latexsym}
\usepackage[empty]{fullpage}
\usepackage{titlesec}
\usepackage{marvosym}
\usepackage[usenames,dvipsnames]{color}
\usepackage{verbatim}
\usepackage{enumitem}
\usepackage[hidelinks]{hyperref}
\usepackage{fancyhdr}
\usepackage[english]{babel}
\usepackage{tabularx}
\usepackage{fontawesome5}
\usepackage{multicol}
\setlength{\multicolsep}{-3.0pt}
\setlength{\columnsep}{-1pt}
\input{glyphtounicode}

\pagestyle{fancy}
\fancyhf{}
\fancyfoot{}
\renewcommand{\headrulewidth}{0pt}
\renewcommand{\footrulewidth}{0pt}

% Adjust margins
\addtolength{\oddsidemargin}{-0.6in}
\addtolength{\evensidemargin}{-0.5in}
\addtolength{\textwidth}{1.19in}
\addtolength{\topmargin}{-.7in}
\addtolength{\textheight}{1.4in}

\urlstyle{same}

\raggedbottom
\raggedright
\setlength{\tabcolsep}{0in}

\titleformat{\section}{
  \vspace{-4pt}\scshape\raggedright\large\bfseries
}{}{0em}{}[\color{black}\titlerule \vspace{-5pt}]

\pdfgentounicode=1

%-------------------------
% Custom commands
\newcommand{\resumeItem}[1]{
  \item\small{{#1 \vspace{-2pt}}}
}

\newcommand{\resumeSubheading}[4]{
  \vspace{-2pt}\item
    \begin{tabular*}{1.0\textwidth}[t]{l@{\extracolsep{\fill}}r}
      \textbf{#1} & \textbf{\small #2} \\
      \textit{\small#3} & \textit{\small #4} \\
    \end{tabular*}\vspace{-7pt}
}

\newcommand{\resumeProjectHeading}[2]{
    \item
    \begin{tabular*}{1.001\textwidth}{l@{\extracolsep{\fill}}r}
      \small#1 & \textbf{\small #2}\\
    \end{tabular*}\vspace{-7pt}
}

\renewcommand\labelitemi{$\vcenter{\hbox{\tiny$\bullet$}}$}

\newcommand{\resumeSubHeadingListStart}{\begin{itemize}[leftmargin=0.0in, label={}]}
\newcommand{\resumeSubHeadingListEnd}{\end{itemize}}
\newcommand{\resumeItemListStart}{\begin{itemize}}
\newcommand{\resumeItemListEnd}{\end{itemize}\vspace{-5pt}}

%-------------------------------------------

\begin{document}"""

    def _generate_header(self, resume: Resume) -> str:
        """Generate resume header with contact info."""
        pi = resume.personal_info
        contact = pi.contact

        # Calculate years of experience
        years = resume.get_total_experience_years()

        header_lines = [
            r"\begin{center}",
            f"{{\\Huge \\scshape {self._escape_latex(pi.name)}}} \\\\",
            r"\vspace{2pt}",
            f"\\textbf{{{self._escape_latex(pi.title)} | {years}+ Years}} \\\\",
            r"\vspace{4pt}",
            r"\small"
        ]

        # Contact details
        contact_parts = []

        if contact.location:
            contact_parts.append(f"\\faHome\\ {self._escape_latex(contact.location)}")

        if contact.phone:
            contact_parts.append(f"\\faPhone\\ {contact.phone}")

        if contact.email:
            contact_parts.append(f"\\href{{mailto:{contact.email}}}{{\\faEnvelope\\ {contact.email}}}")

        if contact.linkedin:
            contact_parts.append(f"\\href{{{contact.linkedin}}}{{\\faLinkedin\\ LinkedIn}}")

        if contact.github:
            contact_parts.append(f"\\href{{{contact.github}}}{{\\faGithub\\ GitHub}}")

        if contact.website:
            contact_parts.append(f"\\href{{{contact.website}}}{{Portfolio}}")

        header_lines.append(" ~ ".join(contact_parts))
        header_lines.append(r"\end{center}")

        return "\n".join(header_lines)

    def _generate_summary(self, summary: str) -> str:
        """Generate profile summary section."""
        return f"""%-----------PROFILE SUMMARY-----------
\\section{{Profile Summary}}
  \\resumeSubHeadingListStart
    \\item {self._escape_latex(summary)}
  \\resumeSubHeadingListEnd
\\vspace{{-16pt}}"""

    def _generate_experiences(self, experiences: List[Experience]) -> str:
        """Generate experience section."""
        lines = [
            "%-----------EXPERIENCE-----------",
            r"\section{Experience}",
            r"  \resumeSubHeadingListStart"
        ]

        for exp in experiences:
            lines.append(self._format_experience(exp))

        lines.append(r"  \resumeSubHeadingListEnd")
        lines.append(r"\vspace{-14pt}")

        return "\n".join(lines)

    def _format_experience(self, exp: Experience) -> str:
        """Format single experience entry."""
        # Format dates
        start_str = exp.start_date.strftime("%d %b %Y")
        end_str = "Present" if exp.end_date is None else exp.end_date.strftime("%d %b %Y")
        date_range = f"{start_str} -- {end_str}"

        # Build experience block
        lines = [
            f"    \\resumeSubheading",
            f"      {{{{{self._escape_latex(exp.company)}}}}}{{{date_range}}}",
            f"      {{{self._escape_latex(exp.title)}}}{{{self._escape_latex(exp.location or '')}}}",
            r"      \resumeItemListStart"
        ]

        # Add bullet points
        for bullet in exp.bullet_points:
            lines.append(f"        \\resumeItem{{{self._escape_latex(bullet.text)}}}")

        lines.append(r"      \resumeItemListEnd")

        return "\n".join(lines)

    def _generate_projects(self, projects: List[Project]) -> str:
        """Generate projects section."""
        lines = [
            "%-----------PROJECTS-----------",
            r"\section{Projects}",
            r"  \vspace{-5pt}",
            r"  \resumeSubHeadingListStart"
        ]

        for proj in projects:
            lines.append(self._format_project(proj))

        lines.append(r"  \resumeSubHeadingListEnd")
        lines.append(r"\vspace{-15pt}")

        return "\n".join(lines)

    def _format_project(self, proj: Project) -> str:
        """Format single project entry."""
        # Format technologies
        tech_str = ", ".join(proj.technologies)

        # Format date
        date_str = proj.date.strftime("%b %Y") if proj.date else ""

        lines = [
            f"    \\resumeProjectHeading",
            f"      {{\\textbf{{{self._escape_latex(proj.name)}}} $|$ \\emph{{{tech_str}}}}}{{{date_str}}}",
            r"      \resumeItemListStart"
        ]

        # Add bullet points
        for bullet in proj.bullet_points:
            lines.append(f"        \\resumeItem{{{self._escape_latex(bullet.text)}}}")

        lines.append(r"      \resumeItemListEnd")
        lines.append(r"    \vspace{-12pt}")

        return "\n".join(lines)

    def _generate_skills(self, skill_categories: List[SkillCategory]) -> str:
        """Generate skills section."""
        lines = [
            "%-----------SKILLS-----------",
            r"\section{Skills}",
            r" \begin{itemize}[leftmargin=0.15in, label={}]",
            r"    \small{\item{"
        ]

        for i, category in enumerate(skill_categories):
            skill_names = [skill.name for skill in category.skills]
            skills_str = ", ".join(skill_names)

            line = f"     \\textbf{{{self._escape_latex(category.category)}}}{{: {self._escape_latex(skills_str)}}}"

            if i < len(skill_categories) - 1:
                line += " \\\\"

            lines.append(line)

        lines.append(r"   }}")
        lines.append(r" \end{itemize}")
        lines.append(r"\vspace{-16pt}")

        return "\n".join(lines)

    def _generate_education(self, education_list: List[Education]) -> str:
        """Generate education section."""
        lines = [
            "%-----------EDUCATION-----------",
            r"\section{Education}",
            r"  \resumeSubHeadingListStart"
        ]

        for edu in education_list:
            date_range = edu.graduation_date.strftime("%Y") if edu.graduation_date else ""
            start_year = int(date_range) - 4 if date_range else ""  # Assume 4-year degree
            date_str = f"{start_year} -- {date_range}" if start_year else date_range

            lines.append(f"    \\resumeSubheading")
            lines.append(f"      {{{self._escape_latex(edu.institution)}}}{{{date_str}}}")
            lines.append(f"      {{{self._escape_latex(edu.degree)}}}{{{self._escape_latex(edu.location or '')}}}")

        lines.append(r"  \resumeSubHeadingListEnd")

        return "\n".join(lines)

    def _escape_latex(self, text: str) -> str:
        """Escape special LaTeX characters."""
        # Characters that need escaping
        replacements = {
            '&': r'\&',
            '%': r'\%',
            '$': r'\$',
            '#': r'\#',
            '_': r'\_',
            '{': r'\{',
            '}': r'\}',
            '~': r'\textasciitilde{}',
            '^': r'\^{}',
            '\\': r'\textbackslash{}',
        }

        for char, replacement in replacements.items():
            text = text.replace(char, replacement)

        return text


def generate_latex_resume(resume: Resume, output_path: Path):
    """
    Convenience function to generate LaTeX resume.

    Args:
        resume: Resume object
        output_path: Output .tex file path
    """
    generator = LaTeXGenerator()
    generator.generate(resume, output_path)
