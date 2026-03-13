"""
Setup script for Resume Customization System.

Run this to:
1. Create .env file with API keys
2. Parse existing resume.tex to master_resume.json
3. Test the system
"""

import os
from pathlib import Path


def create_env_file():
    """Create .env file if it doesn't exist."""
    env_path = Path(".env")

    if env_path.exists():
        print("✓ .env file already exists")
        return

    print("Creating .env file...")

    gemini_key = input("Enter your Gemini API key (or press Enter to skip): ").strip()

    env_content = f"""# AI Provider Configuration
AI_PRIMARY_PROVIDER=gemini
AI_GEMINI_API_KEY={gemini_key}
AI_GEMINI_MODEL=gemini-2.0-flash-exp

# Semantic Cache Configuration
CACHE_ENABLED=true
CACHE_SIMILARITY_THRESHOLD=0.85
CACHE_EMBEDDING_MODEL=all-MiniLM-L6-v2
CACHE_MAX_CACHE_SIZE_MB=1000
CACHE_TTL_DAYS=90

# LaTeX Configuration
LATEX_COMPILER=pdflatex
LATEX_COMPILE_PASSES=2
LATEX_KEEP_INTERMEDIATE=false

# Customization Configuration
CUSTOM_KEYWORD_MATCH_WEIGHT=0.4
CUSTOM_EXPERIENCE_RELEVANCE_WEIGHT=0.35
CUSTOM_SKILLS_MATCH_WEIGHT=0.25
CUSTOM_MAX_EXPERIENCES=4
CUSTOM_MAX_PROJECTS=3
CUSTOM_MAX_BULLET_POINTS=5

# Application Configuration
APP_DEBUG=false
"""

    with open(env_path, 'w') as f:
        f.write(env_content)

    print(f"✓ Created .env file")
    print(f"  Edit .env to add your API keys")


def create_directories():
    """Create required directories."""
    dirs = [
        "data/resumes",
        "data/jobs",
        "data/outputs",
        "data/cache",
        "data/templates",
        "logs"
    ]

    for dir_path in dirs:
        Path(dir_path).mkdir(parents=True, exist_ok=True)

    print("✓ Created directories")


def parse_resume_if_exists():
    """Parse resume.tex if it exists."""
    if not Path("resume.tex").exists():
        print("⚠ resume.tex not found - skipping resume parsing")
        return

    print("\nParsing resume.tex...")

    try:
        from src.latex.parser import parse_resume
        import json

        resume = parse_resume("resume.tex")

        output_path = Path("data/resumes/master_resume.json")
        with open(output_path, 'w') as f:
            json.dump(resume.model_dump(mode='json'), f, indent=2, default=str)

        print(f"✓ Parsed resume saved to: {output_path}")
        print(f"  - {len(resume.experiences)} experiences")
        print(f"  - {len(resume.projects)} projects")
        print(f"  - {len(resume.skills)} skill categories")

    except Exception as e:
        print(f"❌ Error parsing resume: {e}")


def main():
    """Main setup function."""
    print("="*60)
    print("Resume Customization System - Setup")
    print("="*60)
    print()

    create_env_file()
    print()

    create_directories()
    print()

    parse_resume_if_exists()
    print()

    print("="*60)
    print("Setup complete!")
    print("="*60)
    print()
    print("Next steps:")
    print("1. Edit .env file and add your Gemini API key")
    print("2. Ensure resume.tex is in the root directory")
    print("3. Run: python -m src.cli.main parse-resume --input resume.tex --output data/resumes/master_resume.json")
    print("4. Create a job description text file (e.g., job.txt)")
    print("5. Run: python -m src.cli.main customize --job job.txt --output customized_resume.tex")
    print()


if __name__ == "__main__":
    main()
