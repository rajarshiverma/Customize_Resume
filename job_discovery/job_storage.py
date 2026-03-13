"""
Job Storage System using SQLite

Stores discovered jobs, match scores, and application status.
"""

import sqlite3
import json
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Optional
import logging

logger = logging.getLogger(__name__)


class JobStorage:
    """
    Manages job postings in SQLite database.

    Schema:
    - jobs: Core job data
    - job_skills: Extracted skills/keywords
    - applications: Resume generation and application tracking
    """

    def __init__(self, db_path: Path = Path("data/jobs_database.db")):
        """Initialize job storage."""
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_database()

    def _init_database(self):
        """Create database tables if they don't exist."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()

            # Jobs table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS jobs (
                    id TEXT PRIMARY KEY,
                    company TEXT NOT NULL,
                    title TEXT NOT NULL,
                    description TEXT,
                    location TEXT,
                    remote BOOLEAN,
                    url TEXT,
                    source TEXT,
                    posted_date TEXT,
                    discovered_at TEXT,
                    match_score REAL,
                    status TEXT DEFAULT 'pending',
                    raw_data TEXT
                )
            """)

            # Job skills/keywords table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS job_skills (
                    job_id TEXT,
                    skill TEXT,
                    FOREIGN KEY (job_id) REFERENCES jobs(id),
                    PRIMARY KEY (job_id, skill)
                )
            """)

            # Applications table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS applications (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    job_id TEXT,
                    resume_file TEXT,
                    generated_at TEXT,
                    status TEXT DEFAULT 'generated',
                    notes TEXT,
                    FOREIGN KEY (job_id) REFERENCES jobs(id)
                )
            """)

            # Create indexes
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_match_score ON jobs(match_score)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_status ON jobs(status)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_company ON jobs(company)")

            conn.commit()
            logger.info(f"Database initialized at {self.db_path}")

    def add_job(self, job_data: Dict) -> bool:
        """
        Add or update a job posting.

        Args:
            job_data: Dictionary with job information
                Required: id, company, title
                Optional: description, location, remote, url, source, etc.

        Returns:
            bool: True if added/updated, False if already exists with same data
        """
        required_fields = ['id', 'company', 'title']
        for field in required_fields:
            if field not in job_data:
                raise ValueError(f"Missing required field: {field}")

        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()

            # Check if job already exists
            cursor.execute("SELECT id FROM jobs WHERE id = ?", (job_data['id'],))
            exists = cursor.fetchone()

            if exists:
                logger.debug(f"Job {job_data['id']} already exists, skipping")
                return False

            # Insert job
            cursor.execute("""
                INSERT INTO jobs (
                    id, company, title, description, location, remote,
                    url, source, posted_date, discovered_at, match_score,
                    status, raw_data
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                job_data['id'],
                job_data['company'],
                job_data['title'],
                job_data.get('description'),
                job_data.get('location'),
                job_data.get('remote', True),
                job_data.get('url'),
                job_data.get('source'),
                job_data.get('posted_date'),
                datetime.now().isoformat(),
                job_data.get('match_score'),
                job_data.get('status', 'pending'),
                json.dumps(job_data.get('raw_data', {}))
            ))

            # Insert skills if provided
            if 'skills' in job_data:
                for skill in job_data['skills']:
                    cursor.execute("""
                        INSERT OR IGNORE INTO job_skills (job_id, skill)
                        VALUES (?, ?)
                    """, (job_data['id'], skill))

            conn.commit()
            logger.info(f"Added job: {job_data['company']} - {job_data['title']}")
            return True

    def update_match_score(self, job_id: str, match_score: float):
        """Update match score for a job."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE jobs SET match_score = ? WHERE id = ?
            """, (match_score, job_id))
            conn.commit()

    def update_status(self, job_id: str, status: str):
        """
        Update job status.

        Status values: pending, auto_generated, for_review, applied, rejected, ignored
        """
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE jobs SET status = ? WHERE id = ?
            """, (status, job_id))
            conn.commit()

    def add_application(self, job_id: str, resume_file: str, notes: Optional[str] = None):
        """Record that a resume was generated for a job."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO applications (job_id, resume_file, generated_at, notes)
                VALUES (?, ?, ?, ?)
            """, (job_id, resume_file, datetime.now().isoformat(), notes))
            conn.commit()

    def get_job(self, job_id: str) -> Optional[Dict]:
        """Get a specific job by ID."""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM jobs WHERE id = ?", (job_id,))
            row = cursor.fetchone()

            if row:
                return dict(row)
            return None

    def get_jobs_by_status(self, status: str) -> List[Dict]:
        """Get all jobs with a specific status."""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("""
                SELECT * FROM jobs WHERE status = ?
                ORDER BY match_score DESC
            """, (status,))
            return [dict(row) for row in cursor.fetchall()]

    def get_jobs_by_match_range(self, min_score: float, max_score: float) -> List[Dict]:
        """Get jobs within a match score range."""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("""
                SELECT * FROM jobs
                WHERE match_score >= ? AND match_score <= ?
                ORDER BY match_score DESC
            """, (min_score, max_score))
            return [dict(row) for row in cursor.fetchall()]

    def get_high_matches(self, threshold: float = 0.85) -> List[Dict]:
        """Get jobs with match score above threshold."""
        return self.get_jobs_by_match_range(threshold, 1.0)

    def get_pending_review(self, min_score: float = 0.70, max_score: float = 0.85) -> List[Dict]:
        """Get jobs pending manual review."""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("""
                SELECT * FROM jobs
                WHERE match_score >= ?
                AND match_score < ?
                AND status = 'for_review'
                ORDER BY match_score DESC
            """, (min_score, max_score))
            return [dict(row) for row in cursor.fetchall()]

    def get_statistics(self) -> Dict:
        """Get summary statistics."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()

            # Total jobs
            cursor.execute("SELECT COUNT(*) FROM jobs")
            total = cursor.fetchone()[0]

            # By status
            cursor.execute("""
                SELECT status, COUNT(*) as count
                FROM jobs
                GROUP BY status
            """)
            by_status = {row[0]: row[1] for row in cursor.fetchall()}

            # By match score range
            cursor.execute("SELECT COUNT(*) FROM jobs WHERE match_score >= 0.85")
            high_matches = cursor.fetchone()[0]

            cursor.execute("SELECT COUNT(*) FROM jobs WHERE match_score >= 0.70 AND match_score < 0.85")
            medium_matches = cursor.fetchone()[0]

            cursor.execute("SELECT COUNT(*) FROM jobs WHERE match_score < 0.70")
            low_matches = cursor.fetchone()[0]

            # Applications
            cursor.execute("SELECT COUNT(*) FROM applications")
            applications = cursor.fetchone()[0]

            return {
                'total_jobs': total,
                'by_status': by_status,
                'high_matches': high_matches,
                'medium_matches': medium_matches,
                'low_matches': low_matches,
                'applications_generated': applications
            }

    def search_jobs(self, query: str = None, company: str = None,
                    min_match: float = None) -> List[Dict]:
        """Search jobs with filters."""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()

            sql = "SELECT * FROM jobs WHERE 1=1"
            params = []

            if query:
                sql += " AND (title LIKE ? OR description LIKE ?)"
                params.extend([f"%{query}%", f"%{query}%"])

            if company:
                sql += " AND company LIKE ?"
                params.append(f"%{company}%")

            if min_match is not None:
                sql += " AND match_score >= ?"
                params.append(min_match)

            sql += " ORDER BY match_score DESC"

            cursor.execute(sql, params)
            return [dict(row) for row in cursor.fetchall()]


def format_job_summary(storage: JobStorage) -> str:
    """Format job statistics for display."""
    stats = storage.get_statistics()

    lines = [
        "Job Discovery Statistics",
        "=" * 80,
        "",
        f"Total Jobs Discovered: {stats['total_jobs']}",
        "",
        "By Match Score:",
        f"  High (≥85%):    {stats['high_matches']} jobs  → Auto-generate resume",
        f"  Medium (70-84%): {stats['medium_matches']} jobs  → Manual review",
        f"  Low (<70%):      {stats['low_matches']} jobs  → Ignored",
        "",
        "By Status:",
    ]

    for status, count in stats['by_status'].items():
        lines.append(f"  {status:15s}: {count}")

    lines.extend([
        "",
        f"Resumes Generated: {stats['applications_generated']}",
        ""
    ])

    return "\n".join(lines)


if __name__ == "__main__":
    # Test the storage
    storage = JobStorage()

    # Add a test job
    test_job = {
        'id': 'test-123',
        'company': 'Google',
        'title': 'Senior GenAI Engineer',
        'description': 'Build production AI systems with RAG and LLMs',
        'location': 'Remote - India',
        'remote': True,
        'url': 'https://careers.google.com/jobs/test-123',
        'source': 'remoteok',
        'match_score': 0.92,
        'skills': ['Python', 'RAG', 'LLMs', 'AWS']
    }

    storage.add_job(test_job)
    print("Added test job")
    print("\n" + format_job_summary(storage))
