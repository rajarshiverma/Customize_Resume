"""
RemoteOK Job Scraper

Scrapes jobs from RemoteOK.com using their public JSON API.
API Endpoint: https://remoteok.com/api
"""

import requests
import time
import logging
from typing import List, Dict, Optional
from datetime import datetime
from .base_scraper import BaseScraper

logger = logging.getLogger(__name__)


class RemoteOKScraper(BaseScraper):
    """
    Scrapes remote jobs from RemoteOK.com

    RemoteOK provides a public JSON API with no authentication required.
    Rate limit: Be respectful, add delays between requests.
    """

    API_URL = "https://remoteok.com/api"
    USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"

    def __init__(self):
        """Initialize RemoteOK scraper."""
        super().__init__()
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': self.USER_AGENT
        })

    def get_source_name(self) -> str:
        """Return source identifier."""
        return "remoteok"

    def scrape(
        self,
        keywords: Optional[List[str]] = None,
        limit: Optional[int] = None
    ) -> List[Dict]:
        """
        Scrape jobs from RemoteOK.

        Args:
            keywords: Filter by keywords (e.g., ["AI", "ML", "GenAI"])
            limit: Maximum number of jobs to return

        Returns:
            List of standardized job dictionaries
        """
        try:
            logger.info("Fetching jobs from RemoteOK...")

            # Fetch jobs
            response = self.session.get(self.API_URL, timeout=30)
            response.raise_for_status()

            raw_jobs = response.json()

            # First item is legal notice, skip it
            if raw_jobs and isinstance(raw_jobs[0], dict) and 'legal' in raw_jobs[0]:
                raw_jobs = raw_jobs[1:]

            logger.info(f"Fetched {len(raw_jobs)} jobs from RemoteOK")

            # Convert to standardized format
            standardized_jobs = []
            for raw_job in raw_jobs:
                try:
                    std_job = self._parse_remoteok_job(raw_job)
                    if std_job:
                        standardized_jobs.append(std_job)
                except Exception as e:
                    logger.warning(f"Error parsing job: {e}")
                    continue

            # Apply filters
            if keywords:
                standardized_jobs = self.filter_keywords(standardized_jobs, keywords)
                logger.info(f"Filtered to {len(standardized_jobs)} jobs with keywords: {keywords}")

            # Apply limit
            if limit:
                standardized_jobs = standardized_jobs[:limit]

            return standardized_jobs

        except requests.exceptions.RequestException as e:
            logger.error(f"Error fetching from RemoteOK: {e}")
            return []

    def _parse_remoteok_job(self, raw_job: Dict) -> Optional[Dict]:
        """
        Parse RemoteOK job format to standardized format.

        RemoteOK fields:
        - id: Job ID
        - company: Company name
        - position: Job title
        - description: HTML description
        - location: Location string
        - tags: List of tags/skills
        - url: Application URL
        - date: Posted date (ISO format)
        """
        # Skip if missing critical fields
        if not raw_job.get('company') or not raw_job.get('position'):
            return None

        # Generate unique ID
        job_id = self.generate_job_id(
            raw_job.get('company', ''),
            raw_job.get('position', ''),
            raw_job.get('url', '')
        )

        # Extract location
        location = raw_job.get('location', '')

        # Check if remote (RemoteOK is all remote, but double check)
        remote = True

        # Build description
        description = raw_job.get('description', '')

        # Add tags to description
        tags = raw_job.get('tags', [])
        if tags:
            description += f"\n\nSkills: {', '.join(tags)}"

        # Parse posted date
        posted_date = None
        if 'date' in raw_job:
            try:
                # RemoteOK uses ISO format
                posted_date = raw_job['date']
            except:
                pass

        return {
            'id': job_id,
            'company': raw_job.get('company', '').strip(),
            'title': raw_job.get('position', '').strip(),
            'description': description,
            'location': location,
            'remote': remote,
            'url': raw_job.get('url', ''),
            'source': self.source_name,
            'posted_date': posted_date,
            'skills': tags,
            'raw_data': raw_job
        }

    def search_by_tag(self, tag: str) -> List[Dict]:
        """
        Search jobs by tag.

        RemoteOK supports tag-based filtering via URL.
        Example: https://remoteok.com/remote-python-jobs
        """
        tag_url = f"https://remoteok.com/remote-{tag.lower()}-jobs"

        try:
            logger.info(f"Fetching {tag} jobs from RemoteOK...")

            # Note: This returns HTML, not JSON
            # For simplicity, we'll use the main API and filter
            all_jobs = self.scrape()
            filtered = [
                job for job in all_jobs
                if tag.lower() in ' '.join(job.get('skills', [])).lower()
            ]

            logger.info(f"Found {len(filtered)} {tag} jobs")
            return filtered

        except Exception as e:
            logger.error(f"Error searching by tag {tag}: {e}")
            return []


if __name__ == "__main__":
    # Test the scraper
    logging.basicConfig(level=logging.INFO)

    scraper = RemoteOKScraper()

    # Fetch AI/ML jobs
    jobs = scraper.scrape(keywords=["AI", "ML", "Machine Learning", "GenAI"], limit=10)

    print(f"\nFound {len(jobs)} matching jobs:\n")

    for i, job in enumerate(jobs, 1):
        print(f"{i}. [{job['company']}] {job['title']}")
        print(f"   Location: {job['location']}")
        print(f"   URL: {job['url']}")
        print(f"   Skills: {', '.join(job.get('skills', [])[:5])}")
        print()
