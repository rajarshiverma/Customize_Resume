"""
Command-line interface for Resume Customization System.

Usage:
    python -m src.cli.main customize --job job.txt --output customized_resume.tex
    python -m src.cli.main analyze --job job.txt
    python -m src.cli.main parse-resume --input resume.tex --output master_resume.json
"""

import asyncio
import argparse
from pathlib import Path
import json
from datetime import datetime

from src.config import get_config
from src.latex.parser import parse_resume
from src.latex.generator import generate_latex_resume
from src.customization.orchestrator import ResumeCustomizer
from src.models.job_description import (
    JobDescription,
    CustomizationRequest,
    JobType,
    WorkMode
)
from src.utils.logging import get_logger

logger = get_logger(__name__)


def parse_args():
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(
        description="AI-powered resume customization system",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Parse LaTeX resume to JSON
  python -m src.cli.main parse-resume --input resume.tex --output master_resume.json

  # Customize resume for a job
  python -m src.cli.main customize --job job.txt --output customized_resume.tex

  # Analyze job match
  python -m src.cli.main analyze --job job.txt

  # View cache stats
  python -m src.cli.main cache-stats

  # Clear cache
  python -m src.cli.main clear-cache
        """
    )

    subparsers = parser.add_subparsers(dest='command', help='Command to run')

    # Parse resume command
    parse_cmd = subparsers.add_parser('parse-resume', help='Parse LaTeX resume to JSON')
    parse_cmd.add_argument('--input', required=True, help='Input .tex file')
    parse_cmd.add_argument('--output', required=True, help='Output .json file')

    # Customize command
    custom_cmd = subparsers.add_parser('customize', help='Customize resume for job')
    custom_cmd.add_argument('--job', required=True, help='Job description file')
    custom_cmd.add_argument('--output', required=True, help='Output .tex file')
    custom_cmd.add_argument('--no-cache', action='store_true', help='Disable cache')
    custom_cmd.add_argument('--company', help='Company name')
    custom_cmd.add_argument('--title', help='Job title')

    # Analyze command
    analyze_cmd = subparsers.add_parser('analyze', help='Analyze job match')
    analyze_cmd.add_argument('--job', required=True, help='Job description file')
    analyze_cmd.add_argument('--company', help='Company name')
    analyze_cmd.add_argument('--title', help='Job title')

    # Cache commands
    subparsers.add_parser('cache-stats', help='Show cache statistics')
    subparsers.add_parser('clear-cache', help='Clear semantic cache')

    return parser.parse_args()


def load_job_description(file_path: str, company: str = None, title: str = None) -> JobDescription:
    """Load job description from file."""
    path = Path(file_path)

    with open(path, 'r', encoding='utf-8') as f:
        job_text = f.read()

    # Generate job_id
    company_name = company or path.stem
    title_name = title or "position"
    timestamp = datetime.now().strftime("%Y%m%d")
    job_id = f"{company_name}_{title_name}_{timestamp}".replace(" ", "_").lower()

    return JobDescription(
        job_id=job_id,
        title=title_name,
        company=company_name,
        raw_description=job_text,
        job_type=JobType.FULL_TIME,
        work_mode=WorkMode.REMOTE
    )


async def cmd_parse_resume(args):
    """Parse LaTeX resume to JSON."""
    print(f"Parsing resume: {args.input}")

    resume = parse_resume(args.input)

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(resume.model_dump(mode='json'), f, indent=2, default=str)

    print(f"✓ Saved to: {output_path}")
    print(f"  - {len(resume.experiences)} experiences")
    print(f"  - {len(resume.projects)} projects")
    print(f"  - {len(resume.skills)} skill categories")
    print(f"  - {len(resume.education)} education entries")


async def cmd_customize(args):
    """Customize resume for job."""
    print(f"Loading job description: {args.job}")
    job = load_job_description(args.job, args.company, args.title)

    print(f"Initializing customizer...")
    customizer = ResumeCustomizer(use_cache=not args.no_cache)

    print(f"Customizing resume for: {job.company} - {job.title}")
    request = CustomizationRequest(
        job_description=job,
        use_cache=not args.no_cache
    )

    result = await customizer.customize_resume(request)

    print(f"\n✓ Customization complete!")
    print(f"  - Match score: {result.overall_match_score:.1%}")
    print(f"  - Keyword match: {result.keyword_match_score:.1%}")
    print(f"  - Experience match: {result.experience_match_score:.1%}")
    print(f"  - Selected: {len(result.selected_experiences)} experiences, {len(result.selected_projects)} projects")

    if result.from_cache:
        print(f"  - From cache (similarity: {result.cache_similarity:.1%})")

    # Generate customized resume
    print(f"\nGenerating LaTeX resume...")
    customized_resume = customizer.get_customized_resume(result)

    output_path = Path(args.output)
    generate_latex_resume(customized_resume, output_path)

    print(f"✓ Resume saved to: {output_path}")
    print(f"\nAI Reasoning:")
    print(f"{result.customization_reasoning}")


async def cmd_analyze(args):
    """Analyze job match."""
    print(f"Loading job description: {args.job}")
    job = load_job_description(args.job, args.company, args.title)

    print(f"Initializing customizer...")
    customizer = ResumeCustomizer()

    print(f"Analyzing match for: {job.company} - {job.title}")
    analysis = await customizer.analyze_match(job)

    print(f"\n{'='*60}")
    print(f"MATCH ANALYSIS")
    print(f"{'='*60}")
    print(f"\nOverall Fit: {analysis.fit_level.upper()} (confidence: {analysis.confidence:.1%})")

    print(f"\n✓ MATCHED KEYWORDS ({len(analysis.matched_keywords)}):")
    for kw in analysis.matched_keywords[:20]:
        print(f"  - {kw}")

    if analysis.missing_keywords:
        print(f"\n❌ MISSING KEYWORDS ({len(analysis.missing_keywords)}):")
        for kw in analysis.missing_keywords[:15]:
            print(f"  - {kw}")

    if analysis.skill_gaps:
        print(f"\n⚠ SKILL GAPS:")
        for gap in analysis.skill_gaps:
            print(f"  - {gap}")

    if analysis.strong_matches:
        print(f"\n💪 STRONG MATCHES:")
        for match in analysis.strong_matches:
            print(f"  - {match}")

    if analysis.recommendations:
        print(f"\n💡 RECOMMENDATIONS:")
        for rec in analysis.recommendations:
            print(f"  - {rec}")


def cmd_cache_stats(args):
    """Show cache statistics."""
    customizer = ResumeCustomizer()
    stats = customizer.get_cache_stats()

    if not stats:
        print("Cache is disabled")
        return

    print(f"\n{'='*60}")
    print(f"CACHE STATISTICS")
    print(f"{'='*60}")
    print(f"Total entries: {stats['total_entries']}")
    print(f"Total accesses: {stats['total_accesses']}")
    print(f"Avg accesses/entry: {stats['avg_accesses_per_entry']:.1f}")
    print(f"Similarity threshold: {stats['similarity_threshold']}")
    print(f"Database: {stats['db_path']}")

    if stats['oldest_entry']:
        print(f"Oldest entry: {stats['oldest_entry']}")
    if stats['newest_entry']:
        print(f"Newest entry: {stats['newest_entry']}")


def cmd_clear_cache(args):
    """Clear cache."""
    customizer = ResumeCustomizer()

    print("Clearing cache...")
    customizer.clear_cache()
    print("✓ Cache cleared")


def main():
    """Main entry point."""
    args = parse_args()

    if not args.command:
        print("Error: No command specified. Use --help for usage.")
        return 1

    # Run command
    try:
        if args.command == 'parse-resume':
            asyncio.run(cmd_parse_resume(args))
        elif args.command == 'customize':
            asyncio.run(cmd_customize(args))
        elif args.command == 'analyze':
            asyncio.run(cmd_analyze(args))
        elif args.command == 'cache-stats':
            cmd_cache_stats(args)
        elif args.command == 'clear-cache':
            cmd_clear_cache(args)
        else:
            print(f"Unknown command: {args.command}")
            return 1

        return 0

    except Exception as e:
        logger.error(f"Error: {e}", exc_info=True)
        print(f"\nError: {e}")
        return 1


if __name__ == '__main__':
    exit(main())
