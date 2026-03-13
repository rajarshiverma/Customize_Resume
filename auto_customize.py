"""
Fully Automated Resume Customization Pipeline.

This script:
1. Loads master resume JSON
2. Analyzes job description with AI
3. Automatically selects best content
4. Generates customized LaTeX in YOUR exact template format
5. NO manual editing required!

Usage: python auto_customize.py
"""

import json
import re
from google import genai
from pathlib import Path
from datetime import datetime

print("="*70)
print("AUTOMATED RESUME CUSTOMIZATION PIPELINE")
print("="*70)

# Load API key
with open('.env', 'r') as f:
    for line in f:
        if line.startswith('AI_GEMINI_API_KEY'):
            api_key = line.split('=')[1].strip()
            break

client = genai.Client(api_key=api_key)
model_name = "gemini-2.5-flash"

# Load master resume
print("\n[1/5] Loading master resume...")
with open('data/resumes/master_resume.json', 'r') as f:
    master_resume = json.load(f)

# Load job description
print("[2/5] Loading job description...")
with open('data/jobs/airtel_agentic_ai.txt', 'r') as f:
    job_desc = f.read()

# Step 1: AI-powered content selection
print("[3/5] AI is selecting most relevant content...")

selection_prompt = f"""
You are an expert resume customizer. Analyze the resume and job, then select the BEST content.

MASTER RESUME:
{json.dumps(master_resume, indent=2)}

JOB DESCRIPTION:
{job_desc}

TASK: Return a JSON object with your selections:

{{
  "custom_summary": "New 2-3 sentence summary emphasizing Agentic AI platform experience",
  "selected_experiences": [
    {{
      "company": "Epam Systems",
      "include": true,
      "selected_bullets": [0, 1, 2, 3],
      "reason": "All bullets highly relevant"
    }},
    {{
      "company": "Infosys",
      "include": true,
      "selected_bullets": [0, 1, 2, 3, 4],
      "reason": "Strong DevOps and cloud experience"
    }},
    {{
      "company": "Pradan",
      "include": false,
      "reason": "Less relevant for senior platform role"
    }}
  ],
  "selected_projects": [
    {{
      "name": "Enterprise-Grade RAG Platform",
      "include": true,
      "selected_bullets": [0, 1],
      "reason": "Perfect match for Agentic AI platform role"
    }},
    {{
      "name": "Image Analyzer App",
      "include": true,
      "selected_bullets": [0],
      "reason": "Shows RAG + AWS experience"
    }}
  ],
  "skills_priority_order": [
    "GenAI & LLM Systems",
    "Cloud & DevOps",
    "Languages & Data",
    "ML & Data Processing",
    "Foundations"
  ],
  "top_skills_in_category": {{
    "GenAI & LLM Systems": ["Agentic AI", "LangGraph", "RAG (Vector & Graph)", "AWS Bedrock", "HuggingFace", "Transformers", "Google Gemini"],
    "Cloud & DevOps": ["AWS", "Docker", "Kubernetes", "Terraform", "Jenkins", "GitLab CI/CD"],
    "Languages & Data": ["Python", "FastAPI", "Django", "PostgreSQL", "Neo4j", "OpenSearch", "Redis"],
    "ML & Data Processing": ["Sentence-Transformers", "PyTorch", "TensorFlow", "NumPy", "Pandas"],
    "Foundations": ["System Design", "Distributed Systems", "Microservices", "Async Processing", "Agile"]
  }}
}}

INSTRUCTIONS:
- Select only the MOST relevant experiences (2-3)
- For each experience, pick the best 4-5 bullets (use indices 0-based)
- Select 1-2 most relevant projects
- Reorder skills categories by relevance to THIS job
- Within each category, list skills in priority order
- Write a compelling custom summary for THIS specific role
- Return ONLY valid JSON, no extra text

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

print("   - Custom summary generated")
print(f"   - Selected {len([e for e in selections['selected_experiences'] if e['include']])} experiences")
print(f"   - Selected {len([p for p in selections['selected_projects'] if p['include']])} projects")

# Step 2: Build customized resume data
print("[4/5] Building customized resume...")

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
        # Find matching experience
        for exp in master_resume['experiences']:
            if exp['company'] == sel_exp['company']:
                custom_exp = exp.copy()
                # Select specific bullets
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
                # Select specific bullets
                selected_bullets = [proj['bullet_points'][i] for i in sel_proj['selected_bullets']]
                custom_proj['bullet_points'] = selected_bullets
                customized_resume['projects'].append(custom_proj)
                break

# Reorder skills
for cat_name in selections['skills_priority_order']:
    for cat in master_resume['skills']:
        if cat['category'] == cat_name:
            custom_cat = cat.copy()
            # Reorder skills within category if specified
            if cat_name in selections['top_skills_in_category']:
                priority_skills = selections['top_skills_in_category'][cat_name]
                reordered = []
                # Add priority skills first
                for skill_name in priority_skills:
                    for skill in cat['skills']:
                        if skill['name'] == skill_name:
                            reordered.append(skill)
                            break
                # Add remaining skills
                for skill in cat['skills']:
                    if skill not in reordered:
                        reordered.append(skill)
                custom_cat['skills'] = reordered
            customized_resume['skills'].append(custom_cat)
            break

# Save customized JSON
output_json_path = Path("data/outputs/airtel_customized_resume.json")
output_json_path.parent.mkdir(parents=True, exist_ok=True)

with open(output_json_path, 'w') as f:
    json.dump(customized_resume, f, indent=2)

print(f"   - Saved customized JSON to: {output_json_path}")

# Step 3: Generate LaTeX in YOUR exact template format
print("[5/5] Generating LaTeX in your template format...")

# Helper function to escape LaTeX
def escape_latex(text):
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

# Build LaTeX content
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

# Write LaTeX file
output_tex_path = Path("data/outputs/airtel_customized_resume.tex")
with open(output_tex_path, 'w', encoding='utf-8') as f:
    f.write('\n'.join(latex_lines))

print(f"   - Generated LaTeX: {output_tex_path}")

# Summary
print("\n" + "="*70)
print("SUCCESS! CUSTOMIZED RESUME GENERATED")
print("="*70)
print(f"\nFiles created:")
print(f"  1. JSON: {output_json_path}")
print(f"  2. LaTeX: {output_tex_path}")
print(f"\nCustomizations applied:")
print(f"  - Custom summary for Agentic AI role")
print(f"  - {len(customized_resume['experiences'])} most relevant experiences")
print(f"  - {len(customized_resume['projects'])} most relevant projects")
print(f"  - Skills reordered by relevance")
print(f"\nTo compile PDF:")
print(f"  cd data/outputs")
print(f"  pdflatex airtel_customized_resume.tex")
print(f"\nTotal cost: ~$0.02")
print("="*70)
