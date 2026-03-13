"""
Semantic cache manager for resume customizations.

Stores customization results with semantic search capabilities.
Uses SQLite for persistence and numpy for vector similarity search.
"""

import sqlite3
import json
import pickle
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional, List, Dict, Any
import numpy as np

from src.models.job_description import JobDescription, CustomizationResult
from src.semantic_cache.embedder import get_embedder
from src.utils.logging import get_logger

logger = get_logger(__name__)


class CacheEntry:
    """Single cache entry with embedding."""

    def __init__(
        self,
        job_id: str,
        job_description: str,
        embedding: np.ndarray,
        customization_result: Dict[str, Any],
        created_at: datetime
    ):
        self.job_id = job_id
        self.job_description = job_description
        self.embedding = embedding
        self.customization_result = customization_result
        self.created_at = created_at


class SemanticCacheManager:
    """
    Manage semantic cache for resume customizations.

    Stores job descriptions with embeddings and customization results.
    Enables semantic search to find similar jobs and reuse results.
    """

    def __init__(self, db_path: Path, similarity_threshold: float = 0.85):
        """
        Initialize cache manager.

        Args:
            db_path: Path to SQLite database
            similarity_threshold: Minimum similarity for cache hit (0-1)
        """
        self.db_path = db_path
        self.similarity_threshold = similarity_threshold
        self.embedder = get_embedder()

        # Ensure directory exists
        db_path.parent.mkdir(parents=True, exist_ok=True)

        # Initialize database
        self._init_database()

        logger.info(f"Cache manager initialized: {db_path}")

    def _init_database(self):
        """Create database tables if they don't exist."""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS cache_entries (
                    job_id TEXT PRIMARY KEY,
                    job_description TEXT NOT NULL,
                    embedding BLOB NOT NULL,
                    customization_result TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    last_accessed TEXT NOT NULL,
                    access_count INTEGER DEFAULT 0
                )
            """)

            # Index for fast lookup
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_created_at
                ON cache_entries(created_at)
            """)

            conn.commit()
            logger.debug("Database tables initialized")

    def add(
        self,
        job: JobDescription,
        result: CustomizationResult
    ):
        """
        Add customization result to cache.

        Args:
            job: Job description
            result: Customization result
        """
        # Generate embedding if not present
        if job.embedding is None:
            job.embedding = self.embedder.embed(job.raw_description).tolist()

        # Serialize data
        embedding_blob = pickle.dumps(np.array(job.embedding))
        result_json = result.model_dump_json()

        # Insert into database
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT OR REPLACE INTO cache_entries
                (job_id, job_description, embedding, customization_result, created_at, last_accessed, access_count)
                VALUES (?, ?, ?, ?, ?, ?, COALESCE((SELECT access_count FROM cache_entries WHERE job_id = ?), 0))
            """, (
                job.job_id,
                job.raw_description,
                embedding_blob,
                result_json,
                datetime.now().isoformat(),
                datetime.now().isoformat(),
                job.job_id  # For COALESCE
            ))
            conn.commit()

        logger.info(f"Added to cache: {job.job_id}")

    def find_similar(
        self,
        job: JobDescription,
        limit: int = 5
    ) -> List[tuple[CacheEntry, float]]:
        """
        Find similar cached jobs using semantic search.

        Args:
            job: Query job description
            limit: Maximum number of results

        Returns:
            List of (CacheEntry, similarity_score) sorted by similarity
        """
        # Generate embedding for query
        if job.embedding is None:
            job.embedding = self.embedder.embed(job.raw_description).tolist()

        query_embedding = np.array(job.embedding)

        # Load all cache entries
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute("""
                SELECT job_id, job_description, embedding, customization_result, created_at
                FROM cache_entries
            """)

            results = []
            for row in cursor:
                job_id, job_desc, embedding_blob, result_json, created_at = row

                # Deserialize embedding
                cached_embedding = pickle.loads(embedding_blob)

                # Calculate similarity
                similarity = self.embedder.similarity(query_embedding, cached_embedding)

                if similarity >= self.similarity_threshold:
                    result_dict = json.loads(result_json)
                    entry = CacheEntry(
                        job_id=job_id,
                        job_description=job_desc,
                        embedding=cached_embedding,
                        customization_result=result_dict,
                        created_at=datetime.fromisoformat(created_at)
                    )
                    results.append((entry, similarity))

        # Sort by similarity descending
        results.sort(key=lambda x: x[1], reverse=True)

        return results[:limit]

    def get(self, job_id: str) -> Optional[CustomizationResult]:
        """
        Get cached result by exact job_id.

        Args:
            job_id: Job identifier

        Returns:
            CustomizationResult if found, None otherwise
        """
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute("""
                SELECT customization_result FROM cache_entries
                WHERE job_id = ?
            """, (job_id,))

            row = cursor.fetchone()
            if row:
                result_dict = json.loads(row[0])

                # Update access stats
                conn.execute("""
                    UPDATE cache_entries
                    SET last_accessed = ?, access_count = access_count + 1
                    WHERE job_id = ?
                """, (datetime.now().isoformat(), job_id))
                conn.commit()

                return CustomizationResult(**result_dict)

        return None

    def get_or_find_similar(
        self,
        job: JobDescription
    ) -> Optional[tuple[CustomizationResult, float]]:
        """
        Try exact match first, then semantic search.

        Args:
            job: Job description

        Returns:
            (CustomizationResult, similarity_score) if found, None otherwise
        """
        # Try exact match
        exact_result = self.get(job.job_id)
        if exact_result:
            logger.info(f"Cache hit (exact): {job.job_id}")
            return (exact_result, 1.0)

        # Try semantic search
        similar = self.find_similar(job, limit=1)
        if similar:
            entry, similarity = similar[0]
            logger.info(f"Cache hit (semantic): {entry.job_id} (similarity: {similarity:.2f})")

            result = CustomizationResult(**entry.customization_result)
            # Mark as from cache
            result.from_cache = True
            result.cache_similarity = similarity

            # Update access stats
            with sqlite3.connect(self.db_path) as conn:
                conn.execute("""
                    UPDATE cache_entries
                    SET last_accessed = ?, access_count = access_count + 1
                    WHERE job_id = ?
                """, (datetime.now().isoformat(), entry.job_id))
                conn.commit()

            return (result, similarity)

        logger.info(f"Cache miss: {job.job_id}")
        return None

    def cleanup_old_entries(self, ttl_days: int = 90):
        """
        Remove old cache entries.

        Args:
            ttl_days: Time-to-live in days
        """
        cutoff_date = datetime.now() - timedelta(days=ttl_days)

        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute("""
                DELETE FROM cache_entries
                WHERE created_at < ?
            """, (cutoff_date.isoformat(),))

            deleted_count = cursor.rowcount
            conn.commit()

        logger.info(f"Cleaned up {deleted_count} old cache entries")
        return deleted_count

    def clear(self):
        """Clear entire cache."""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("DELETE FROM cache_entries")
            conn.commit()

        logger.info("Cache cleared")

    def get_stats(self) -> Dict[str, Any]:
        """
        Get cache statistics.

        Returns:
            Dictionary with cache stats
        """
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute("""
                SELECT
                    COUNT(*) as total_entries,
                    SUM(access_count) as total_accesses,
                    AVG(access_count) as avg_accesses,
                    MIN(created_at) as oldest_entry,
                    MAX(created_at) as newest_entry
                FROM cache_entries
            """)

            row = cursor.fetchone()

            return {
                "total_entries": row[0] or 0,
                "total_accesses": row[1] or 0,
                "avg_accesses_per_entry": row[2] or 0,
                "oldest_entry": row[3],
                "newest_entry": row[4],
                "db_path": str(self.db_path),
                "similarity_threshold": self.similarity_threshold
            }
