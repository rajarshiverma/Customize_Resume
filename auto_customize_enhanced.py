"""
Enhanced Fully Automated Resume Customization Pipeline.

This script:
1. Checks if resume already exists for the company
2. Loads master resume JSON
3. Analyzes job description with AI
4. Automatically selects best content
5. Generates proper file naming (Name_1.pdf, Name_2.pdf, etc.)
6. Compiles LaTeX to PDF automatically
7. Tracks which resume was sent to which company
8. NO manual editing required!

Usage:
    python auto_customize_enhanced.py --job data/jobs/airtel_agentic_ai.txt --company "Airtel"
    python auto_customize_enhanced.py --job path/to/job.txt --company "Company Name"
"""

import json
import re
import sys
import argparse
from google import genai
from pathlib import Path
from datetime import datetime
# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent / 'src'))

from utils.pdf_compiler import compile_latex_to_pdf, PDFCompilationError, check_latex_installation
from utils.resume_tracker import ResumeTracker, format_tracker_display


def parse_args():
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(
        description='Automatically customize resume for a job'
    )
    parser.add_argument(
        '--job',
        type=str,
        required=True,
        help='Path to job description file'
    )
    parser.add_argument(
        '--company',
        type=str,
        required=True,
        help='Company name (e.g., "Airtel", "Google")'
    )
    parser.add_argument(
        '--role',
        type=str,
        help='Job title/role (optional, will be extracted if not provided)'
    )
    parser.add_argument(
        '--master',
        type=str,
        default='data/resumes/master_resume.json',
        help='Path to master resume JSON'
    )
    parser.add_argument(
        '--reuse',
        action='store_true',
        help='Reuse existing resume if one exists for this company'
    )
    return parser.parse_args()


def escape_latex(text):
    """Escape special LaTeX characters."""
    if text is None:
        return ''
    text = str(text)
    replacements = {
        '&': r'\&', '%': r'\%', '$': r'\$', '#': r'\#',
        '_': r'\_', '{': r'\{', '}': r'\}',
        '~': r'\textasciitilde{}', '^': r'\^{}',
    }
    for char, replacement in replacements.items():
        text = text.replace(char, replacement)
    return text


def generate_latex(customized_resume: dict) -> str:
    """Generate LaTeX content from customized resume."""
    latex_lines = []

    # Preamble (exact same as original)
    latex_lines.append(r"""%-------------------------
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
\usepackage{fontawesome5}
\usepackage{tabularx}
\input{glyphtounicode}

\pagestyle{fancy}
\fancyhf{}
\fancyfoot{}
\renewcommand{\headrulewidth}{0pt}
\renewcommand{\footrulewidth}{0pt}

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

\begin{document}""")

    # Header
    pi = customized_resume['personal_info']
    contact = pi['contact']

    latex_lines.append(r"""
%----------HEADING----------
\begin{center}
    {\Huge \scshape """ + escape_latex(pi['name']) + r"""} \\ \vspace{2pt}
    \textbf{""" + escape_latex(pi['title']) + r"""} \\ \vspace{4pt}
    \small""")

    contact_parts = []
    if contact.get('location'):
        contact_parts.append(r"\faHome\ " + escape_latex(contact['location']))
    if contact.get('phone'):
        contact_parts.append(r"\faPhone\ " + contact['phone'])
    if contact.get('email'):
        contact_parts.append(r"\href{mailto:" + contact['email'] + r"}{\faEnvelope\ " + contact['email'] + "}")
    if contact.get('linkedin'):
        contact_parts.append(r"\href{" + contact['linkedin'] + r"}{\faLinkedin\ LinkedIn}")
    if contact.get('github'):
        contact_parts.append(r"\href{" + contact['github'] + r"}{\faGithub\ GitHub}")
    if contact.get('website'):
        contact_parts.append(r"\href{" + contact['website'] + r"}{Portfolio}")

    latex_lines.append("    " + " ~ ".join(contact_parts))
    latex_lines.append(r"\end{center}")

    # Profile Summary
    latex_lines.append(r"""
%-----------PROFILE SUMMARY-----------
\section{Profile Summary}
  \resumeSubHeadingListStart
    \item """ + escape_latex(pi['summary']) + r"""
  \resumeSubHeadingListEnd
\vspace{-16pt}""")

    # Experience
    latex_lines.append(r"""
%-----------EXPERIENCE-----------
\section{Experience}
  \resumeSubHeadingListStart""")

    for exp in customized_resume['experiences']:
        # Format dates
        start = exp['start_date']
        end = exp.get('end_date')
        if end:
            date_str = f"{start} -- {end}"
        else:
            date_str = f"{start} -- Present"

        latex_lines.append(r"""
    \resumeSubheading
      {\href{https://www.""" + exp['company'].lower().replace(' ', '') + r""".com}{""" + escape_latex(exp['company']) + r"""}}{""" + date_str + r"""}
      {""" + escape_latex(exp['title']) + r"""}{""" + escape_latex(exp.get('location', '')) + r"""}
      \resumeItemListStart""")

        for bullet in exp['bullet_points']:
            latex_lines.append(r"        \resumeItem{" + escape_latex(bullet['text']) + "}")

        latex_lines.append(r"      \resumeItemListEnd")

    latex_lines.append(r"""  \resumeSubHeadingListEnd
\vspace{-14pt}""")

    # Projects
    if customized_resume['projects']:
        latex_lines.append(r"""
%-----------PROJECTS-----------
\section{Projects}
  \vspace{-5pt}
  \resumeSubHeadingListStart""")

        for proj in customized_resume['projects']:
            tech_str = ", ".join(proj['technologies'])
            date_str = proj.get('date', '')
            if isinstance(date_str, str) and len(date_str) > 7:
                # Format date if it's ISO format
                try:
                    dt = datetime.fromisoformat(date_str)
                    date_str = dt.strftime("%b %Y")
                except:
                    pass

            latex_lines.append(r"""
    \resumeProjectHeading
      {\textbf{""" + escape_latex(proj['name']) + r"""} $|$ \emph{""" + escape_latex(tech_str) + r"""}}{""" + date_str + r"""}
      \resumeItemListStart""")

            for bullet in proj['bullet_points']:
                latex_lines.append(r"        \resumeItem{" + escape_latex(bullet['text']) + "}")

            latex_lines.append(r"      \resumeItemListEnd")
            latex_lines.append(r"    \vspace{-12pt}")

        latex_lines.append(r"""  \resumeSubHeadingListEnd
\vspace{-15pt}""")

    # Skills
    latex_lines.append(r"""
%-----------SKILLS-----------
\section{Skills}
 \begin{itemize}[leftmargin=0.15in, label={}]
    \small{\item{""")

    for i, cat in enumerate(customized_resume['skills']):
        skill_names = [s['name'] for s in cat['skills']]
        skills_str = ", ".join(skill_names)
        line = f"     \\textbf{{{escape_latex(cat['category'])}}}{{: {escape_latex(skills_str)}}}"
        if i < len(customized_resume['skills']) - 1:
            line += " \\\\"
        latex_lines.append(line)

    latex_lines.append(r"""   }}
 \end{itemize}
\vspace{-16pt}""")

    # Education
    latex_lines.append(r"""
%-----------EDUCATION-----------
\section{Education}
  \resumeSubHeadingListStart""")

    for edu in customized_resume['education']:
        grad_date = edu['graduation_date']
        if isinstance(grad_date, str):
            try:
                dt = datetime.fromisoformat(grad_date)
                grad_year = dt.year
            except:
                grad_year = 2020
        else:
            grad_year = 2020

        start_year = grad_year - 4
        date_range = f"{start_year} -- {grad_year}"

        latex_lines.append(r"""
    \resumeSubheading
      {""" + escape_latex(edu['institution']) + r"""}{""" + date_range + r"""}
      {""" + escape_latex(edu['degree']) + r"""}{""" + escape_latex(edu.get('location', '')) + r"""}""")

    latex_lines.append(r"""  \resumeSubHeadingListEnd

\end{document}""")

    return '\n'.join(latex_lines)


def main():
    args = parse_args()

    print("=" * 70)
    print("ENHANCED AUTOMATED RESUME CUSTOMIZATION PIPELINE")
    print("=" * 70)

    # Initialize tracker
    tracker_file = Path("data/resume_tracker.json")
    tracker = ResumeTracker(tracker_file)

    # Check for existing resume
    existing_resume = tracker.find_resume_for_company(args.company)
    if existing_resume and args.reuse:
        print(f"\n[OK] Found existing resume for {args.company}: {existing_resume}")
        print(f"     Using --reuse flag, skipping generation.")
        print("\nResume location:")
        print(f"  data/outputs/{existing_resume}")
        return

    if existing_resume:
        print(f"\n[INFO] Found existing resume for {args.company}: {existing_resume}")
        print(f"       Generating new version (use --reuse to skip)")

    # Load API key
    print("\n[1/7] Loading configuration...")
    env_file = Path('.env')
    if not env_file.exists():
        print("ERROR: .env file not found!")
        sys.exit(1)

    with open(env_file, 'r') as f:
        for line in f:
            if line.startswith('AI_GEMINI_API_KEY'):
                api_key = line.split('=')[1].strip()
                break

    client = genai.Client(api_key=api_key)
model_name = "gemini-2.5-flash"

    # Load master resume
    print(f"[2/7] Loading master resume from {args.master}...")
    master_file = Path(args.master)
    if not master_file.exists():
        print(f"ERROR: Master resume not found: {args.master}")
        sys.exit(1)

    with open(master_file, 'r', encoding='utf-8') as f:
        master_resume = json.load(f)

    # Load job description
    print(f"[3/7] Loading job description from {args.job}...")
    job_file = Path(args.job)
    if not job_file.exists():
        print(f"ERROR: Job description not found: {args.job}")
        sys.exit(1)

    with open(job_file, 'r', encoding='utf-8') as f:
        job_desc = f.read()

    # AI-powered content selection
    print("[4/7] AI is analyzing job and selecting content...")

    selection_prompt = f"""
You are an expert resume customizer. Analyze the resume and job, then select the BEST content.

MASTER RESUME:
{json.dumps(master_resume, indent=2)}

JOB DESCRIPTION:
{job_desc}

TASK: Return a JSON object with your selections:

{{
  "job_title_extracted": "Extracted job title from description",
  "custom_summary": "New 2-3 sentence summary emphasizing relevant skills",
  "selected_experiences": [
    {{
      "company": "Company Name",
      "include": true,
      "selected_bullets": [0, 1, 2],
      "reason": "Why included"
    }}
  ],
  "selected_projects": [
    {{
      "name": "Project Name",
      "include": true,
      "selected_bullets": [0, 1],
      "reason": "Why included"
    }}
  ],
  "skills_priority_order": ["Category1", "Category2", ...],
  "top_skills_in_category": {{
    "Category1": ["skill1", "skill2", ...],
    "Category2": ["skill1", "skill2", ...]
  }},
  "match_score": 0.85
}}

INSTRUCTIONS:
- Extract the job title from the description
- Select 2-3 most relevant experiences
- For each experience, pick 4-5 best bullets
- Select 1-2 most relevant projects
- Reorder skills by relevance
- Write compelling custom summary
- Provide match score (0.0-1.0)
- Return ONLY valid JSON

Return the selection JSON now:
"""

    response = client.models.generate_content(model=model_name, contents=selection_prompt)

    # Parse AI response
    response_text = response.text.strip()
    if response_text.startswith('```'):
        lines = response_text.split('\n')
        json_lines = [line for line in lines if not line.strip().startswith('```')]
        response_text = '\n'.join(json_lines).strip()

    selections = json.loads(response_text)

    # Extract job title
    job_title = args.role if args.role else selections.get('job_title_extracted', 'Position')
    match_score = selections.get('match_score', 0.0)

    print(f"   - Job Title: {job_title}")
    print(f"   - Match Score: {match_score*100:.0f}%")
    print(f"   - Selected {len([e for e in selections['selected_experiences'] if e['include']])} experiences")
    print(f"   - Selected {len([p for p in selections['selected_projects'] if p['include']])} projects")

    # Build customized resume
    print("[5/7] Building customized resume...")

    customized_resume = {
        'personal_info': master_resume['personal_info'].copy(),
        'experiences': [],
        'projects': [],
        'skills': [],
        'education': master_resume['education'].copy()
    }

    # Apply custom summary
    customized_resume['personal_info']['summary'] = selections['custom_summary']

    # Filter experiences
    for sel_exp in selections['selected_experiences']:
        if sel_exp['include']:
            for exp in master_resume['experiences']:
                if exp['company'] == sel_exp['company']:
                    custom_exp = exp.copy()
                    selected_bullets = [exp['bullet_points'][i] for i in sel_exp['selected_bullets']]
                    custom_exp['bullet_points'] = selected_bullets
                    customized_resume['experiences'].append(custom_exp)
                    break

    # Filter projects
    for sel_proj in selections['selected_projects']:
        if sel_proj['include']:
            for proj in master_resume['projects']:
                if proj['name'] == sel_proj['name']:
                    custom_proj = proj.copy()
                    selected_bullets = [proj['bullet_points'][i] for i in sel_proj['selected_bullets']]
                    custom_proj['bullet_points'] = selected_bullets
                    customized_resume['projects'].append(custom_proj)
                    break

    # Reorder skills
    for cat_name in selections['skills_priority_order']:
        for cat in master_resume['skills']:
            if cat['category'] == cat_name:
                custom_cat = cat.copy()
                if cat_name in selections['top_skills_in_category']:
                    priority_skills = selections['top_skills_in_category'][cat_name]
                    reordered = []
                    for skill_name in priority_skills:
                        for skill in cat['skills']:
                            if skill['name'] == skill_name:
                                reordered.append(skill)
                                break
                    for skill in cat['skills']:
                        if skill not in reordered:
                            reordered.append(skill)
                    custom_cat['skills'] = reordered
                customized_resume['skills'].append(custom_cat)
                break

    # Generate filenames using tracker
    user_name = master_resume['personal_info']['name']
    resume_filename = tracker.get_next_resume_name(user_name, extension="pdf")
    base_name = resume_filename.replace('.pdf', '')

    print(f"   - Resume will be named: {resume_filename}")

    # Save customized JSON
    output_dir = Path("data/outputs")
    output_dir.mkdir(parents=True, exist_ok=True)

    json_path = output_dir / f"{base_name}.json"
    with open(json_path, 'w', encoding='utf-8') as f:
        json.dump(customized_resume, f, indent=2)

    print(f"   - Saved JSON: {json_path.name}")

    # Generate LaTeX
    print("[6/7] Generating LaTeX...")
    latex_content = generate_latex(customized_resume)

    tex_path = output_dir / f"{base_name}.tex"
    with open(tex_path, 'w', encoding='utf-8') as f:
        f.write(latex_content)

    print(f"   - Saved LaTeX: {tex_path.name}")

    # Compile to PDF
    print("[7/7] Compiling to PDF...")

    if not check_latex_installation():
        print("\n[!] WARNING: pdflatex is not installed!")
        print("    LaTeX file generated but PDF compilation skipped.")
        print("\n    To compile manually:")
        print(f"    1. Install LaTeX (MiKTeX for Windows)")
        print(f"    2. Run: pdflatex {tex_path}")
        pdf_path = None
    else:
        try:
            pdf_path = compile_latex_to_pdf(tex_path, output_dir=output_dir, cleanup=True)
            print(f"   [OK] PDF compiled: {pdf_path.name}")
        except PDFCompilationError as e:
            print(f"\n[!] PDF compilation failed: {e}")
            pdf_path = None

    # Update tracker
    tracker.add_resume(
        resume_file=resume_filename,
        company=args.company,
        job_title=job_title,
        job_description_file=args.job,
        match_score=match_score
    )

    # Success summary
    print("\n" + "=" * 70)
    print("SUCCESS! CUSTOMIZED RESUME GENERATED")
    print("=" * 70)
    print(f"\nFiles created:")
    print(f"  1. JSON: {json_path}")
    print(f"  2. LaTeX: {tex_path}")
    if pdf_path:
        print(f"  3. PDF: {pdf_path}")
    print(f"\nResume Details:")
    print(f"  - Company: {args.company}")
    print(f"  - Role: {job_title}")
    print(f"  - Match: {match_score*100:.0f}%")
    print(f"  - File: {resume_filename}")
    print(f"\nTracker updated: {tracker_file}")
    print(f"Total cost: ~$0.02")
    print("=" * 70)


if __name__ == "__main__":
    main()
