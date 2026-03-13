"""
Resume Tracker Utility

Manages resume versions and tracks which resume was sent to which company.
"""

import json
import logging
from pathlib import Path
from typing import Dict, Optional, List
from datetime import datetime

logger = logging.getLogger(__name__)


class ResumeTracker:
    """
    Tracks resume versions and company mappings.

    Maintains a JSON file that maps resume files to companies:
    {
        "Rajarshi_Verma_1.pdf": {
            "company": "Airtel",
            "job_title": "Agentic AI Platform",
            "created_at": "2026-02-23T10:30:00",
            "job_description_file": "airtel_agentic_ai.txt",
            "match_score": 0.90
        }
    }
    """

    def __init__(self, tracker_file: Path):
        """
        Initialize the resume tracker.

        Args:
            tracker_file: Path to the tracker JSON file
        """
        self.tracker_file = Path(tracker_file)
        self.data = self._load()

    def _load(self) -> Dict:
        """Load tracker data from file."""
        if self.tracker_file.exists():
            try:
                with open(self.tracker_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception as e:
                logger.error(f"Error loading tracker file: {e}")
                return {}
        return {}

    def _save(self):
        """Save tracker data to file."""
        try:
            self.tracker_file.parent.mkdir(parents=True, exist_ok=True)
            with open(self.tracker_file, 'w', encoding='utf-8') as f:
                json.dump(self.data, f, indent=2, ensure_ascii=False)
            logger.debug(f"Saved tracker to {self.tracker_file}")
        except Exception as e:
            logger.error(f"Error saving tracker file: {e}")
            raise

    def get_next_resume_name(self, user_name: str, extension: str = "pdf") -> str:
        """
        Generate the next available resume filename.

        Args:
            user_name: Full name of the user (e.g., "Rajarshi Verma")
            extension: File extension (default: "pdf")

        Returns:
            str: Next available filename (e.g., "Rajarshi_Verma_3.pdf")
        """
        # Convert name to filename format (e.g., "Rajarshi Verma" -> "Rajarshi_Verma")
        base_name = user_name.replace(" ", "_")

        # Find existing resumes with this base name
        existing_indices = []
        for filename in self.data.keys():
            if filename.startswith(base_name):
                # Extract index from filename (e.g., "Rajarshi_Verma_3.pdf" -> 3)
                try:
                    # Remove extension and base name, get the index
                    parts = filename.replace(f".{extension}", "").split("_")
                    if parts[-1].isdigit():
                        existing_indices.append(int(parts[-1]))
                except:
                    continue

        # Get next index
        next_index = max(existing_indices) + 1 if existing_indices else 1

        return f"{base_name}_{next_index}.{extension}"

    def find_resume_for_company(self, company: str) -> Optional[str]:
        """
        Check if a resume already exists for a company.

        Args:
            company: Company name to search for

        Returns:
            Optional[str]: Resume filename if found, None otherwise
        """
        company_lower = company.lower()
        for resume_file, info in self.data.items():
            if info.get('company', '').lower() == company_lower:
                logger.info(f"Found existing resume for {company}: {resume_file}")
                return resume_file
        return None

    def add_resume(
        self,
        resume_file: str,
        company: str,
        job_title: str,
        job_description_file: str,
        match_score: Optional[float] = None,
        additional_metadata: Optional[Dict] = None
    ):
        """
        Add or update a resume entry in the tracker.

        Args:
            resume_file: Name of the resume file
            company: Company name
            job_title: Job title/role
            job_description_file: Job description file used
            match_score: Optional match score (0.0-1.0)
            additional_metadata: Any additional metadata to store
        """
        entry = {
            'company': company,
            'job_title': job_title,
            'created_at': datetime.now().isoformat(),
            'job_description_file': job_description_file,
        }

        if match_score is not None:
            entry['match_score'] = round(match_score, 2)

        if additional_metadata:
            entry.update(additional_metadata)

        self.data[resume_file] = entry
        self._save()
        logger.info(f"Added resume to tracker: {resume_file} -> {company}")

    def get_resume_info(self, resume_file: str) -> Optional[Dict]:
        """
        Get information about a specific resume.

        Args:
            resume_file: Resume filename

        Returns:
            Optional[Dict]: Resume info if found, None otherwise
        """
        return self.data.get(resume_file)

    def list_all_resumes(self) -> List[Dict]:
        """
        Get a list of all tracked resumes.

        Returns:
            List[Dict]: List of resume entries with filenames
        """
        return [
            {'filename': filename, **info}
            for filename, info in self.data.items()
        ]

    def delete_resume(self, resume_file: str) -> bool:
        """
        Remove a resume from the tracker.

        Args:
            resume_file: Resume filename to remove

        Returns:
            bool: True if removed, False if not found
        """
        if resume_file in self.data:
            del self.data[resume_file]
            self._save()
            logger.info(f"Removed resume from tracker: {resume_file}")
            return True
        return False


def format_tracker_display(tracker: ResumeTracker) -> str:
    """
    Format tracker data for display.

    Args:
        tracker: ResumeTracker instance

    Returns:
        str: Formatted string for display
    """
    resumes = tracker.list_all_resumes()

    if not resumes:
        return "No resumes tracked yet."

    lines = ["Resume Tracker", "=" * 80, ""]

    for resume in sorted(resumes, key=lambda x: x['created_at'], reverse=True):
        lines.append(f"[FILE] {resume['filename']}")
        lines.append(f"       Company: {resume['company']}")
        lines.append(f"       Role: {resume['job_title']}")
        lines.append(f"       Created: {resume['created_at'][:10]}")

        if 'match_score' in resume:
            lines.append(f"       Match: {resume['match_score']*100:.0f}%")

        lines.append("")

    return "\n".join(lines)


if __name__ == "__main__":
    # Test the tracker
    tracker = ResumeTracker(Path("data/resume_tracker.json"))

    # Test name generation
    print(f"Next resume: {tracker.get_next_resume_name('Rajarshi Verma')}")

    # Test adding an entry
    tracker.add_resume(
        resume_file="Rajarshi_Verma_1.pdf",
        company="Airtel",
        job_title="SM - Agentic AI Platform",
        job_description_file="airtel_agentic_ai.txt",
        match_score=0.90
    )

    # Display tracker
    print(format_tracker_display(tracker))
