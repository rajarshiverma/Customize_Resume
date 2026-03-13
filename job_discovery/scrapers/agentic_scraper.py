"""
Agentic Web Scraper for Career Pages

Uses AI (Gemini) to intelligently scrape and extract structured data
from company career pages.
"""

import requests
import json
import logging
import re
from typing import List, Dict, Optional
from bs4 import BeautifulSoup
from google import genai
from pathlib import Path
from .base_scraper import BaseScraper

logger = logging.getLogger(__name__)


class AgenticScraper(BaseScraper):
    """
    AI-powered scraper for company career pages.

    Uses Gemini to:
    1. Navigate career pages
    2. Extract job postings
    3. Parse unstructured job descriptions
    4. Return structured data
    """

    USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"

    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize agentic scraper.

        Args:
            api_key: Gemini API key (will read from .env if not provided)
        """
        super().__init__()

        # Load API key
        if not api_key:
            api_key = self._load_api_key()

        genai.configure(api_key=api_key)
        self.model = genai.GenerativeModel('gemini-2.5-flash')

        self.session = requests.Session()
        self.session.headers.update({'User-Agent': self.USER_AGENT})

    def get_source_name(self) -> str:
        """Return source identifier."""
        return "agentic"

    def _load_api_key(self) -> str:
        """Load API key from .env file."""
        env_file = Path('.env')
        if not env_file.exists():
            raise ValueError("No API key provided and .env file not found")

        with open(env_file, 'r') as f:
            for line in f:
                if line.startswith('AI_GEMINI_API_KEY'):
                    return line.split('=')[1].strip()

        raise ValueError("AI_GEMINI_API_KEY not found in .env")

    def scrape(
        self,
        url: str,
        filters: Optional[Dict] = None
    ) -> List[Dict]:
        """
        Scrape jobs from a career page using AI.

        Args:
            url: Career page URL (e.g., "https://www.atlassian.com/company/careers/all-jobs")
            filters: Optional filters like {"location": "Remote - India", "keywords": ["AI", "ML"]}

        Returns:
            List of standardized job dictionaries
        """
        try:
            logger.info(f"Scraping career page: {url}")

            # Fetch the page
            response = self.session.get(url, timeout=30)
            response.raise_for_status()

            html_content = response.text

            # Use BeautifulSoup to extract text (cleaner for AI)
            soup = BeautifulSoup(html_content, 'html.parser')

            # Remove script and style elements
            for script in soup(["script", "style"]):
                script.decompose()

            # Get text
            page_text = soup.get_text(separator='\n', strip=True)

            # Truncate if too long (Gemini has limits)
            max_length = 50000
            if len(page_text) > max_length:
                logger.warning(f"Page text too long ({len(page_text)} chars), truncating to {max_length}")
                page_text = page_text[:max_length]

            # Ask AI to extract jobs
            extracted_jobs = self._extract_jobs_with_ai(url, page_text, filters)

            logger.info(f"Extracted {len(extracted_jobs)} jobs from {url}")

            return extracted_jobs

        except Exception as e:
            logger.error(f"Error scraping {url}: {e}")
            return []

    def _extract_jobs_with_ai(
        self,
        url: str,
        page_text: str,
        filters: Optional[Dict] = None
    ) -> List[Dict]:
        """
        Use AI to extract structured job data from page text.
        """
        # Build filter instructions
        filter_instructions = ""
        if filters:
            filter_parts = []
            if 'location' in filters:
                filter_parts.append(f"- Location must contain: {filters['location']}")
            if 'keywords' in filters:
                filter_parts.append(f"- Title or description must contain one of: {', '.join(filters['keywords'])}")
            if filter_parts:
                filter_instructions = "\nFILTERS (only include jobs that match):\n" + "\n".join(filter_parts)

        prompt = f"""
You are a job data extraction expert. Extract ALL job postings from this career page.

CAREER PAGE URL: {url}

PAGE TEXT:
{page_text}

{filter_instructions}

TASK: Return a JSON array of job objects. Each job must have:
{{
  "company": "Company name",
  "title": "Job title",
  "description": "Full job description (combine all relevant text)",
  "location": "Job location (e.g., 'Remote - India', 'San Francisco, CA')",
  "remote": true/false,
  "url": "Job application URL (extract from page or construct from base URL)"
}}

INSTRUCTIONS:
- Extract EVERY job posting on the page
- For description, combine all relevant text about the job (responsibilities, requirements, etc.)
- If no URL is found, use the base URL
- Set remote=true if location contains "remote", "anywhere", or "work from home"
- Return ONLY the JSON array, no extra text
- If no jobs found, return empty array []

Return the JSON array now:
"""

        try:
            response = self.client.models.generate_content(model=model_name, contents=prompt)
            response_text = response.text.strip()

            # Parse JSON from response
            if response_text.startswith('```'):
                # Extract JSON from markdown code block
                lines = response_text.split('\n')
                json_lines = [line for line in lines if not line.strip().startswith('```')]
                response_text = '\n'.join(json_lines).strip()

            jobs_data = json.loads(response_text)

            # Standardize each job
            standardized_jobs = []
            for raw_job in jobs_data:
                try:
                    std_job = self._standardize_agentic_job(raw_job, url)
                    if std_job:
                        standardized_jobs.append(std_job)
                except Exception as e:
                    logger.warning(f"Error standardizing job: {e}")
                    continue

            return standardized_jobs

        except json.JSONDecodeError as e:
            logger.error(f"AI returned invalid JSON: {e}")
            logger.debug(f"Response text: {response_text[:500]}")
            return []
        except Exception as e:
            logger.error(f"Error in AI extraction: {e}")
            return []

    def _standardize_agentic_job(self, raw_job: Dict, source_url: str) -> Optional[Dict]:
        """Convert AI-extracted job to standardized format."""
        # Validate required fields
        if not raw_job.get('company') or not raw_job.get('title'):
            return None

        # Generate unique ID
        job_id = self.generate_job_id(
            raw_job.get('company', ''),
            raw_job.get('title', ''),
            raw_job.get('url', source_url)
        )

        # Extract company from URL if not provided
        company = raw_job.get('company', '')
        if not company:
            # Try to extract from URL
            match = re.search(r'://(?:www\.)?([^./]+)', source_url)
            if match:
                company = match.group(1).capitalize()

        return {
            'id': job_id,
            'company': company.strip(),
            'title': raw_job.get('title', '').strip(),
            'description': raw_job.get('description', ''),
            'location': raw_job.get('location', ''),
            'remote': raw_job.get('remote', False),
            'url': raw_job.get('url', source_url),
            'source': self.source_name,
            'posted_date': None,  # Usually not available from scraped pages
            'raw_data': raw_job
        }

    def scrape_multiple(self, company_configs: List[Dict]) -> List[Dict]:
        """
        Scrape multiple company career pages.

        Args:
            company_configs: List of dicts with 'url' and optional 'filters'
                Example: [
                    {"url": "https://atlassian.com/careers", "filters": {"location": "Remote"}},
                    {"url": "https://google.com/careers", "filters": {"keywords": ["AI"]}}
                ]

        Returns:
            Combined list of all jobs
        """
        all_jobs = []

        for config in company_configs:
            url = config['url']
            filters = config.get('filters', {})

            jobs = self.scrape(url, filters)
            all_jobs.extend(jobs)

            # Be respectful - add delay between companies
            import time
            time.sleep(2)

        # Deduplicate
        all_jobs = self.deduplicate(all_jobs)

        logger.info(f"Scraped {len(all_jobs)} unique jobs from {len(company_configs)} companies")
        return all_jobs


if __name__ == "__main__":
    # Test the agentic scraper
    logging.basicConfig(level=logging.INFO)

    scraper = AgenticScraper()

    # Test with a sample career page
    jobs = scraper.scrape(
        url="https://www.atlassian.com/company/careers/all-jobs",
        filters={"location": "Remote", "keywords": ["Engineer"]}
    )

    print(f"\nFound {len(jobs)} jobs:\n")

    for i, job in enumerate(jobs[:5], 1):  # Show first 5
        print(f"{i}. [{job['company']}] {job['title']}")
        print(f"   Location: {job['location']}")
        print(f"   Remote: {job['remote']}")
        print(f"   URL: {job['url']}")
        print()
