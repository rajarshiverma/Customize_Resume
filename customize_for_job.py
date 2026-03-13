"""
Customize resume for specific job using Gemini AI.

This script:
1. Loads master resume JSON
2. Analyzes job description
3. Shows match analysis
4. Generates customized resume recommendations
"""

import json
from google import genai
from pathlib import Path

# Load API key
with open('.env', 'r') as f:
    for line in f:
        if line.startswith('AI_GEMINI_API_KEY'):
            api_key = line.split('=')[1].strip()
            break

client = genai.Client(api_key=api_key)
model_name = "gemini-2.5-flash"

# Load master resume
print("Loading master resume...")
with open('data/resumes/master_resume.json', 'r') as f:
    resume = json.load(f)

# Load job description
print("Loading job description...")
with open('data/jobs/airtel_agentic_ai.txt', 'r') as f:
    job_desc = f.read()

print("\n" + "="*70)
print("ANALYZING MATCH: Airtel Agentic AI Platform")
print("="*70)

# Create analysis prompt
prompt = f"""
You are an expert resume consultant and ATS specialist.

CANDIDATE RESUME SUMMARY:
Name: {resume['personal_info']['name']}
Title: {resume['personal_info']['title']}
Total Experience: {len(resume['experiences'])} positions

EXPERIENCES:
{chr(10).join([f"- {exp['title']} at {exp['company']} ({len(exp['bullet_points'])} achievements)" for exp in resume['experiences']])}

KEY SKILLS:
{chr(10).join([f"- {cat['category']}: {', '.join([s['name'] for s in cat['skills'][:8]])}" for cat in resume['skills']])}

PROJECTS:
{chr(10).join([f"- {proj['name']}: {', '.join(proj['technologies'][:5])}" for proj in resume['projects']])}

TARGET JOB:
{job_desc}

TASK 1: MATCH ANALYSIS
Provide a detailed match analysis:

1. OVERALL FIT SCORE (0-100%): Rate how well the candidate matches
2. MATCHED REQUIREMENTS: List specific requirements they meet (with evidence from resume)
3. MISSING/WEAK AREAS: What they lack or need to strengthen
4. COMPETITIVE ADVANTAGES: What makes them stand out for THIS role
5. KEY EXPERIENCES TO HIGHLIGHT: Which 2-3 work experiences are most relevant
6. KEY PROJECTS TO HIGHLIGHT: Which 1-2 projects are most relevant
7. SKILLS TO EMPHASIZE: Top 10 skills to put first
8. CUSTOMIZATION STRATEGY: How to position their experience for maximum impact

Be specific and reference actual resume content. Focus on Agentic AI, LLMs, platform engineering, and distributed systems experience.

Format your response clearly with headers and bullet points.
"""

print("\nAnalyzing with Gemini AI...\n")
response = client.models.generate_content(model=model_name, contents=prompt)

print(response.text)

print("\n" + "="*70)
print("CUSTOMIZATION RECOMMENDATIONS")
print("="*70)

# Create customization prompt
custom_prompt = f"""
Based on the analysis above, provide SPECIFIC customization recommendations:

RESUME DATA:
{json.dumps(resume, indent=2)}

JOB:
{job_desc}

TASK 2: CUSTOMIZATION ACTIONS
Provide actionable recommendations:

1. PROFILE SUMMARY: Write a new 2-3 sentence summary emphasizing Agentic AI platform experience
2. EXPERIENCE PRIORITIZATION:
   - Which experiences to include (recommend top 3)
   - For each, which bullet points to emphasize (top 4-5 per experience)
   - Any bullet points to rewrite for better keyword match

3. PROJECTS SELECTION: Which 1-2 projects to include and why

4. SKILLS REORDERING: List top 15 skills in priority order for THIS job

5. KEYWORDS TO ADD: Any industry keywords to naturally incorporate

Be concrete and reference actual resume content by title/company name.
"""

print("\nGenerating specific customizations...\n")
custom_response = client.models.generate_content(model=model_name, contents=custom_prompt)

print(custom_response.text)

print("\n" + "="*70)
print("NEXT STEPS")
print("="*70)
print("""
1. Review the analysis above
2. Decide which recommendations to apply
3. We can now:
   - Generate a customized JSON with selected content
   - Create a new LaTeX resume in your template format
   - Generate a PDF for application

Cost: ~$0.02 for this analysis
Time: ~30 seconds

Would you like to proceed with generating the customized resume?
""")
