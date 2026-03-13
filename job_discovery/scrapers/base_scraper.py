"""
Base Scraper Interface

Abstract base class for all job scrapers.
"""

from abc import ABC, abstractmethod
from typing import List, Dict, Optional
import logging
import hashlib

logger = logging.getLogger(__name__)


class BaseScraper(ABC):
    """
    Abstract base class for job scrapers.

    All scrapers must implement:
    - scrape(): Fetch jobs from the source
    - get_source_name(): Return source identifier
    """

    def __init__(self):
        """Initialize scraper."""
        self.source_name = self.get_source_name()

    @abstractmethod
    def scrape(self, **kwargs) -> List[Dict]:
        """
        Scrape jobs from the source.

        Returns:
            List of job dictionaries with standardized fields:
            - id: Unique identifier
            - company: Company name
            - title: Job title
            - description: Full job description
            - location: Job location
            - remote: Boolean, is it remote?
            - url: Application URL
            - source: Source name
            - posted_date: When job was posted (ISO format)
            - raw_data: Original data from source
        """
        pass

    @abstractmethod
    def get_source_name(self) -> str:
        """Return the name of this job source."""
        pass

    def generate_job_id(self, company: str, title: str, url: str = "") -> str:
        """
        Generate a unique ID for a job posting.

        Uses hash of company + title + url to create stable IDs.
        """
        unique_string = f"{company}:{title}:{url}".lower()
        hash_object = hashlib.md5(unique_string.encode())
        return f"{self.source_name}_{hash_object.hexdigest()[:12]}"

    def standardize_job(self, raw_job: Dict) -> Dict:
        """
        Convert raw job data to standardized format.

        Subclasses should override this to map their specific fields.
        """
        return {
            'id': self.generate_job_id(
                raw_job.get('company', 'unknown'),
                raw_job.get('title', 'unknown'),
                raw_job.get('url', '')
            ),
            'company': raw_job.get('company'),
            'title': raw_job.get('title'),
            'description': raw_job.get('description'),
            'location': raw_job.get('location'),
            'remote': raw_job.get('remote', True),
            'url': raw_job.get('url'),
            'source': self.source_name,
            'posted_date': raw_job.get('posted_date'),
            'raw_data': raw_job
        }

    def filter_remote(self, jobs: List[Dict]) -> List[Dict]:
        """Filter for remote jobs only."""
        return [job for job in jobs if job.get('remote', False)]

    def filter_keywords(self, jobs: List[Dict], keywords: List[str]) -> List[Dict]:
        """Filter jobs by keywords in title or description."""
        if not keywords:
            return jobs

        filtered = []
        for job in jobs:
            text = f"{job.get('title', '')} {job.get('description', '')}".lower()
            if any(keyword.lower() in text for keyword in keywords):
                filtered.append(job)

        return filtered

    def deduplicate(self, jobs: List[Dict]) -> List[Dict]:
        """Remove duplicate jobs based on ID."""
        seen = set()
        unique_jobs = []

        for job in jobs:
            job_id = job['id']
            if job_id not in seen:
                seen.add(job_id)
                unique_jobs.append(job)
            else:
                logger.debug(f"Duplicate job filtered: {job_id}")

        return unique_jobs
