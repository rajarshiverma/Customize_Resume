"""
Job Discovery Monitor

Main orchestrator for job discovery, matching, and resume generation.
"""

import sys
import json
import logging
import argparse
from pathlib import Path
from typing import List, Dict
import warnings

warnings.filterwarnings("ignore", category=FutureWarning, module="google.generativeai")

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from job_discovery.scrapers.remoteok_scraper import RemoteOKScraper
from job_discovery.scrapers.agentic_scraper import AgenticScraper
from job_discovery.job_matcher import JobMatcher
from job_discovery.job_storage import JobStorage, format_job_summary

logger = logging.getLogger(__name__)


class JobMonitor:
    """
    Main job discovery orchestrator.

    Workflow:
    1. Scrape jobs from multiple sources
    2. Calculate match scores
    3. Classify by threshold:
       - ≥85%: Auto-generate resume
       - 70-84%: Save for manual review
       - <70%: Ignore
    4. Store in database
    """

    def __init__(
        self,
        storage_path: Path = Path("data/jobs_database.db"),
        master_resume_path: Path = Path("data/resumes/master_resume.json")
    ):
        """Initialize job monitor."""
        self.storage = JobStorage(storage_path)
        self.matcher = JobMatcher(master_resume_path)
        self.remoteok_scraper = RemoteOKScraper()
        self.agentic_scraper = AgenticScraper()

        logger.info("Job Monitor initialized")

    def discover_jobs(
        self,
        keywords: List[str] = None,
        use_remoteok: bool = True,
        company_pages: List[Dict] = None
    ) -> List[Dict]:
        """
        Discover jobs from all sources.

        Args:
            keywords: Keywords to filter jobs (e.g., ["AI", "ML", "GenAI"])
            use_remoteok: Whether to use RemoteOK API
            company_pages: List of company career page configs for agentic scraping

        Returns:
            List of all discovered jobs
        """
        all_jobs = []

        # Scrape RemoteOK
        if use_remoteok:
            logger.info("Scraping RemoteOK...")
            try:
                remoteok_jobs = self.remoteok_scraper.scrape(keywords=keywords)
                all_jobs.extend(remoteok_jobs)
                logger.info(f"Found {len(remoteok_jobs)} jobs from RemoteOK")
            except Exception as e:
                logger.error(f"Error scraping RemoteOK: {e}")

        # Scrape company pages with agentic scraper
        if company_pages:
            logger.info(f"Scraping {len(company_pages)} company career pages...")
            try:
                agentic_jobs = self.agentic_scraper.scrape_multiple(company_pages)
                all_jobs.extend(agentic_jobs)
                logger.info(f"Found {len(agentic_jobs)} jobs from company pages")
            except Exception as e:
                logger.error(f"Error in agentic scraping: {e}")

        # Deduplicate across sources
        seen_ids = set()
        unique_jobs = []
        for job in all_jobs:
            if job['id'] not in seen_ids:
                seen_ids.add(job['id'])
                unique_jobs.append(job)

        logger.info(f"Total unique jobs discovered: {len(unique_jobs)}")
        return unique_jobs

    def match_and_classify(self, jobs: List[Dict]) -> Dict[str, List[Dict]]:
        """
        Match jobs against resume and classify by threshold.

        Returns:
            Dict with keys: 'auto_generate', 'for_review', 'ignored'
        """
        classified = {
            'auto_generate': [],  # ≥85%
            'for_review': [],     # 70-84%
            'ignored': []         # <70%
        }

        logger.info(f"Matching {len(jobs)} jobs against your profile...")

        for i, job in enumerate(jobs, 1):
            try:
                # Calculate match
                match_result = self.matcher.calculate_match(
                    job['description'],
                    job['title']
                )

                # Add match info to job
                job['match_score'] = match_result['overall_score']
                job['match_details'] = match_result

                # Classify
                score = match_result['overall_score']
                if score >= 0.85:
                    job['status'] = 'auto_generate'
                    classified['auto_generate'].append(job)
                elif score >= 0.70:
                    job['status'] = 'for_review'
                    classified['for_review'].append(job)
                else:
                    job['status'] = 'ignored'
                    classified['ignored'].append(job)

                if i % 10 == 0:
                    logger.info(f"Processed {i}/{len(jobs)} jobs...")

            except Exception as e:
                logger.error(f"Error matching job {job.get('id')}: {e}")
                job['status'] = 'error'
                continue

        logger.info(f"Matching complete:")
        logger.info(f"  Auto-generate (≥85%): {len(classified['auto_generate'])}")
        logger.info(f"  For review (70-84%): {len(classified['for_review'])}")
        logger.info(f"  Ignored (<70%): {len(classified['ignored'])}")

        return classified

    def store_jobs(self, jobs: List[Dict]) -> int:
        """
        Store jobs in database.

        Returns:
            Number of new jobs added
        """
        new_count = 0

        for job in jobs:
            try:
                if self.storage.add_job(job):
                    new_count += 1
            except Exception as e:
                logger.error(f"Error storing job {job.get('id')}: {e}")
                continue

        logger.info(f"Stored {new_count} new jobs in database")
        return new_count

    def auto_generate_resumes(self, jobs: List[Dict]) -> List[str]:
        """
        Auto-generate resumes for high-match jobs.

        Returns:
            List of resume filenames generated
        """
        if not jobs:
            logger.info("No jobs for auto-generation")
            return []

        logger.info(f"Auto-generating resumes for {len(jobs)} high-match jobs...")

        generated_resumes = []

        for job in jobs:
            try:
                # Import here to avoid circular dependency
                import subprocess

                company = job['company']
                title = job['title']
                job_id = job['id']

                # Create job description file
                job_file = Path(f"data/jobs/auto_{job_id}.txt")
                job_file.parent.mkdir(parents=True, exist_ok=True)

                with open(job_file, 'w', encoding='utf-8') as f:
                    f.write(f"Company: {company}\n")
                    f.write(f"Title: {title}\n")
                    f.write(f"Location: {job.get('location', 'Remote')}\n")
                    f.write(f"URL: {job.get('url', '')}\n\n")
                    f.write(job['description'])

                # Generate resume
                logger.info(f"Generating resume for {company} - {title}")

                result = subprocess.run([
                    sys.executable,
                    'auto_customize_enhanced.py',
                    '--job', str(job_file),
                    '--company', company,
                    '--role', title
                ], capture_output=True, text=True)

                if result.returncode == 0:
                    # Extract resume filename from output
                    resume_file = f"{job['company'].replace(' ', '_')}_{job_id[:6]}.pdf"
                    generated_resumes.append(resume_file)

                    # Update storage
                    self.storage.update_status(job_id, 'auto_generated')
                    self.storage.add_application(job_id, resume_file, f"Auto-generated, match: {job['match_score']*100:.0f}%")

                    logger.info(f"✓ Resume generated: {resume_file}")
                else:
                    logger.error(f"Resume generation failed: {result.stderr}")

            except Exception as e:
                logger.error(f"Error auto-generating resume for {job['company']}: {e}")
                continue

        logger.info(f"Generated {len(generated_resumes)} resumes")
        return generated_resumes

    def scan(
        self,
        keywords: List[str] = None,
        use_remoteok: bool = True,
        company_pages: List[Dict] = None,
        auto_generate: bool = True
    ) -> Dict:
        """
        Full scan: discover, match, classify, store, and optionally auto-generate.

        Returns:
            Summary statistics
        """
        logger.info("=" * 80)
        logger.info("STARTING JOB DISCOVERY SCAN")
        logger.info("=" * 80)

        # Step 1: Discover jobs
        jobs = self.discover_jobs(keywords, use_remoteok, company_pages)

        if not jobs:
            logger.warning("No jobs discovered")
            return {'jobs_discovered': 0}

        # Step 2: Match and classify
        classified = self.match_and_classify(jobs)

        # Step 3: Store in database
        all_jobs = (
            classified['auto_generate'] +
            classified['for_review'] +
            classified['ignored']
        )
        new_count = self.store_jobs(all_jobs)

        # Step 4: Auto-generate resumes (if enabled)
        generated_resumes = []
        if auto_generate and classified['auto_generate']:
            generated_resumes = self.auto_generate_resumes(classified['auto_generate'])

        # Summary
        summary = {
            'jobs_discovered': len(jobs),
            'new_jobs_stored': new_count,
            'auto_generate_count': len(classified['auto_generate']),
            'for_review_count': len(classified['for_review']),
            'ignored_count': len(classified['ignored']),
            'resumes_generated': len(generated_resumes)
        }

        logger.info("=" * 80)
        logger.info("SCAN COMPLETE")
        logger.info("=" * 80)
        logger.info(f"Jobs discovered: {summary['jobs_discovered']}")
        logger.info(f"New jobs stored: {summary['new_jobs_stored']}")
        logger.info(f"High matches (≥85%): {summary['auto_generate_count']}")
        logger.info(f"For review (70-84%): {summary['for_review_count']}")
        logger.info(f"Ignored (<70%): {summary['ignored_count']}")
        logger.info(f"Resumes generated: {summary['resumes_generated']}")
        logger.info("=" * 80)

        return summary

    def list_jobs(self, category: str = 'all', min_match: float = None):
        """
        List jobs from database.

        Args:
            category: 'all', 'high', 'review', 'ignored', 'applied'
            min_match: Minimum match score filter
        """
        if category == 'high':
            jobs = self.storage.get_high_matches()
        elif category == 'review':
            jobs = self.storage.get_pending_review()
        elif category == 'ignored':
            jobs = self.storage.get_jobs_by_match_range(0, 0.70)
        elif category == 'applied':
            jobs = self.storage.get_jobs_by_status('applied')
        else:
            jobs = self.storage.search_jobs(min_match=min_match)

        if not jobs:
            print(f"No jobs found in category: {category}")
            return

        print(f"\n{'='*80}")
        print(f"Jobs - {category.upper()}")
        print(f"{'='*80}\n")

        for i, job in enumerate(jobs, 1):
            match = job.get('match_score', 0) * 100
            print(f"{i}. [{match:.0f}%] {job['company']} - {job['title']}")
            print(f"   Location: {job['location']}")
            print(f"   Status: {job['status']}")
            print(f"   URL: {job['url']}")
            print()


def main():
    """CLI interface for job monitor."""
    parser = argparse.ArgumentParser(description='Job Discovery Monitor')

    parser.add_argument(
        '--scan',
        action='store_true',
        help='Scan for new jobs'
    )

    parser.add_argument(
        '--list',
        type=str,
        choices=['all', 'high', 'review', 'ignored', 'applied'],
        help='List jobs by category'
    )

    parser.add_argument(
        '--stats',
        action='store_true',
        help='Show statistics'
    )

    parser.add_argument(
        '--keywords',
        type=str,
        nargs='+',
        default=["AI", "ML", "Machine Learning", "GenAI", "LLM", "Deep Learning"],
        help='Keywords to filter jobs'
    )

    parser.add_argument(
        '--no-auto',
        action='store_true',
        help='Disable auto-resume generation'
    )

    parser.add_argument(
        '--company-pages',
        type=str,
        help='JSON file with company pages to scrape'
    )

    args = parser.parse_args()

    # Setup logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

    # Initialize monitor
    monitor = JobMonitor()

    # Handle commands
    if args.scan:
        # Load company pages if provided
        company_pages = None
        if args.company_pages:
            with open(args.company_pages, 'r') as f:
                company_pages = json.load(f)

        # Run scan
        monitor.scan(
            keywords=args.keywords,
            use_remoteok=True,
            company_pages=company_pages,
            auto_generate=not args.no_auto
        )

    elif args.list:
        monitor.list_jobs(category=args.list)

    elif args.stats:
        print(format_job_summary(monitor.storage))

    else:
        parser.print_help()


if __name__ == "__main__":
    main()
