"""
LLM-based resume parser - works with ANY LaTeX format.

Instead of brittle regex patterns, we use Gemini to intelligently
parse the resume content regardless of template format.
"""

import json
from google import genai
from pathlib import Path
from datetime import datetime

# Load API key
with open('.env', 'r') as f:
    for line in f:
        if line.startswith('AI_GEMINI_API_KEY'):
            api_key = line.split('=')[1].strip()
            break

client = genai.Client(api_key=api_key)
model_name = "gemini-2.5-flash"

print("Reading resume.tex...")
with open('resume.tex', 'r', encoding='utf-8') as f:
    resume_content = f.read()

print("Parsing with Gemini AI (this may take 10-15 seconds)...")

prompt = f"""
You are a resume parsing expert. Parse this LaTeX resume and extract ALL information into a structured JSON format.

LATEX RESUME:
{resume_content}

TASK: Extract and return a JSON object with this EXACT structure:

{{
  "personal_info": {{
    "name": "Full name",
    "title": "Professional title/headline",
    "summary": "Professional summary text",
    "contact": {{
      "email": "email@example.com",
      "phone": "+1-555-1234" or null,
      "linkedin": "https://linkedin.com/in/..." or null,
      "github": "https://github.com/..." or null,
      "website": "https://..." or null,
      "location": "City, State" or null
    }}
  }},
  "experiences": [
    {{
      "company": "Company Name",
      "title": "Job Title",
      "location": "City, State" or null,
      "start_date": "2020-01-01",
      "end_date": "2023-12-31" or null (if current),
      "description": "Brief role description" or null,
      "bullet_points": [
        {{
          "text": "Achievement description",
          "keywords": ["keyword1", "keyword2"],
          "importance_score": 0.7
        }}
      ],
      "keywords": ["tech1", "tech2"],
      "relevance_score": 0.5
    }}
  ],
  "education": [
    {{
      "institution": "University Name",
      "degree": "B.S. Computer Science",
      "location": "City, State" or null,
      "graduation_date": "2020-06-01",
      "gpa": 3.8 or null,
      "honors": ["Honor 1"] or null,
      "relevant_coursework": ["Course 1"] or null
    }}
  ],
  "skills": [
    {{
      "category": "Programming Languages",
      "skills": [
        {{
          "name": "Python",
          "level": "advanced",
          "years": 5 or null
        }}
      ]
    }}
  ],
  "projects": [
    {{
      "name": "Project Name",
      "description": "Project description",
      "technologies": ["Python", "AWS"],
      "bullet_points": [
        {{
          "text": "Achievement",
          "keywords": ["keyword"],
          "importance_score": 0.7
        }}
      ],
      "url": "https://..." or null,
      "date": "2024-12-01" or null,
      "relevance_score": 0.5
    }}
  ],
  "certifications": [
    {{
      "name": "AWS Certified Solutions Architect",
      "issuer": "Amazon Web Services",
      "date": "2023-06-01",
      "expiry_date": "2026-06-01" or null,
      "credential_id": "ABC123" or null,
      "url": "https://..." or null
    }}
  ],
  "metadata": {{
    "source": "resume.tex",
    "parsed_at": "{datetime.now().isoformat()}",
    "parsed_by": "gemini-llm"
  }}
}}

IMPORTANT INSTRUCTIONS:
1. Extract ALL content - do not skip any sections
2. For keywords: identify technical terms, tools, frameworks, methodologies
3. For dates: use ISO format YYYY-MM-DD
4. For current positions: set end_date to null
5. For skill levels: use "beginner", "intermediate", "advanced", or "expert"
6. Extract bullet points exactly as written, preserving achievements
7. Return ONLY the JSON object, no additional text or explanation
8. Ensure all JSON is valid and properly formatted

Return the complete JSON now:
"""

# Generate JSON
response = client.models.generate_content(model=model_name, contents=prompt)

print("Parsing complete! Validating JSON...")

try:
    # Extract JSON from response (handle markdown code blocks)
    response_text = response.text.strip()

    # Remove markdown code blocks if present
    if response_text.startswith('```'):
        lines = response_text.split('\n')
        json_lines = []
        in_code_block = False

        for line in lines:
            if line.strip().startswith('```'):
                in_code_block = not in_code_block
                continue
            if in_code_block or not line.strip().startswith('```'):
                json_lines.append(line)

        response_text = '\n'.join(json_lines).strip()

    # Parse JSON
    parsed_data = json.loads(response_text)

    # Save to file
    output_path = Path("data/resumes/master_resume.json")
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(parsed_data, f, indent=2)

    print("\n" + "="*60)
    print("SUCCESS! Resume parsed with LLM")
    print("="*60)
    print(f"Saved to: {output_path}")
    print(f"\nSummary:")
    print(f"  - Name: {parsed_data['personal_info']['name']}")
    print(f"  - Title: {parsed_data['personal_info']['title']}")
    print(f"  - Experiences: {len(parsed_data.get('experiences', []))}")
    print(f"  - Projects: {len(parsed_data.get('projects', []))}")
    print(f"  - Skills: {len(parsed_data.get('skills', []))} categories")
    print(f"  - Education: {len(parsed_data.get('education', []))}")
    print(f"  - Certifications: {len(parsed_data.get('certifications', []))}")

    print(f"\nCost: ~$0.01")
    print(f"Time: ~10-15 seconds")
    print("\nYou can now edit data/resumes/master_resume.json if needed!")
    print("="*60)

except json.JSONDecodeError as e:
    print(f"\nERROR: Failed to parse JSON response")
    print(f"Error: {e}")
    print(f"\nRaw response (first 500 chars):")
    print(response.text[:500])
    print("\nSaving raw response to data/resumes/raw_response.txt for debugging...")

    with open("data/resumes/raw_response.txt", 'w', encoding='utf-8') as f:
        f.write(response.text)

except Exception as e:
    print(f"\nERROR: {e}")
    print(f"Response: {response.text[:200]}")
