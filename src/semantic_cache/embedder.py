"""
Semantic embedder for job descriptions.

Uses sentence-transformers to create vector embeddings for semantic similarity matching.
"""

from typing import List
import numpy as np
from sentence_transformers import SentenceTransformer
from src.utils.logging import get_logger

logger = get_logger(__name__)


class SemanticEmbedder:
    """
    Generate and compare semantic embeddings for text.

    Uses sentence-transformers models for efficient CPU-based embeddings.
    """

    def __init__(self, model_name: str = "all-MiniLM-L6-v2"):
        """
        Initialize the embedder.

        Args:
            model_name: Sentence-transformers model name
                       Default: all-MiniLM-L6-v2 (fast, 384-dim embeddings)
        """
        logger.info(f"Loading embedding model: {model_name}")
        self.model = SentenceTransformer(model_name)
        self.dimension = self.model.get_sentence_embedding_dimension()
        logger.info(f"Model loaded. Embedding dimension: {self.dimension}")

    def embed(self, text: str) -> np.ndarray:
        """
        Generate embedding for text.

        Args:
            text: Input text

        Returns:
            Embedding vector as numpy array
        """
        embedding = self.model.encode(text, convert_to_numpy=True)
        return embedding

    def embed_batch(self, texts: List[str]) -> np.ndarray:
        """
        Generate embeddings for multiple texts (faster than individual).

        Args:
            texts: List of input texts

        Returns:
            Array of embeddings (shape: [len(texts), dimension])
        """
        embeddings = self.model.encode(texts, convert_to_numpy=True, show_progress_bar=False)
        return embeddings

    def similarity(self, embedding1: np.ndarray, embedding2: np.ndarray) -> float:
        """
        Calculate cosine similarity between two embeddings.

        Args:
            embedding1: First embedding vector
            embedding2: Second embedding vector

        Returns:
            Similarity score (0-1, higher is more similar)
        """
        # Cosine similarity
        dot_product = np.dot(embedding1, embedding2)
        norm1 = np.linalg.norm(embedding1)
        norm2 = np.linalg.norm(embedding2)

        if norm1 == 0 or norm2 == 0:
            return 0.0

        similarity = dot_product / (norm1 * norm2)

        # Convert from [-1, 1] to [0, 1]
        return float((similarity + 1) / 2)

    def find_most_similar(
        self,
        query_embedding: np.ndarray,
        candidate_embeddings: List[np.ndarray],
        threshold: float = 0.0
    ) -> List[tuple[int, float]]:
        """
        Find most similar embeddings from candidates.

        Args:
            query_embedding: Query embedding
            candidate_embeddings: List of candidate embeddings
            threshold: Minimum similarity threshold

        Returns:
            List of (index, similarity_score) sorted by similarity (descending)
        """
        similarities = []

        for idx, candidate in enumerate(candidate_embeddings):
            score = self.similarity(query_embedding, candidate)
            if score >= threshold:
                similarities.append((idx, score))

        # Sort by score descending
        similarities.sort(key=lambda x: x[1], reverse=True)

        return similarities


# Global embedder instance (singleton)
_embedder = None


def get_embedder(model_name: str = "all-MiniLM-L6-v2") -> SemanticEmbedder:
    """
    Get global embedder instance (singleton).

    Args:
        model_name: Model to use

    Returns:
        SemanticEmbedder instance
    """
    global _embedder
    if _embedder is None:
        _embedder = SemanticEmbedder(model_name)
    return _embedder
