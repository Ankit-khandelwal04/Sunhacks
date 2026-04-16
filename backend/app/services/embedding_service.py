"""
Embedding Service — v4.1 RAG Support.

Generate text embeddings using Ollama's nomic-embed-text model for
semantic similarity computations in RAG-based policy retrieval.

Features:
- Uses nomic-embed-text model (768 dimensions)
- Batch processing for efficiency
- Embedding caching with document hash keys
- Cosine similarity computation
- Graceful error handling

Validates: Requirements 3.1-3.10
"""

import os
import time
import logging
import hashlib
import requests
import numpy as np
from typing import Optional, List, Dict

logger = logging.getLogger(__name__)


class EmbeddingService:
    """
    Service for generating text embeddings using Ollama.
    
    Features:
    - Uses nomic-embed-text model (768 dimensions)
    - Batch processing for efficiency
    - Embedding caching with document hash keys
    - Cosine similarity computation
    - Graceful error handling
    
    Validates: Requirements 3.1-3.10
    """
    
    def __init__(
        self,
        base_url: Optional[str] = None,
        model: Optional[str] = None,
        timeout: int = 30,
    ):
        """
        Initialize embedding service.
        
        Args:
            base_url: Ollama server URL (default: http://localhost:11434)
            model: Embedding model name (default: nomic-embed-text)
            timeout: Request timeout in seconds
        """
        self.base_url = base_url or os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
        self.model = model or os.getenv("OLLAMA_EMBEDDING_MODEL", "nomic-embed-text")
        self.timeout = timeout
        self.cache: Dict[str, np.ndarray] = {}  # Hash → embedding
        
        logger.info(f"Initialized EmbeddingService with model={self.model}, base_url={self.base_url}")
    
    def embed_text(self, text: str) -> Optional[np.ndarray]:
        """
        Generate embedding for a single text.
        
        Args:
            text: Input text to embed
            
        Returns:
            768-dimensional numpy array, or None if failed
            
        Validates: Requirement 3.2, 3.8, 3.10
        """
        # Check cache
        text_hash = hashlib.sha256(text.encode()).hexdigest()
        if text_hash in self.cache:
            logger.debug("Embedding cache hit")
            return self.cache[text_hash]
        
        try:
            start = time.time()
            response = requests.post(
                f"{self.base_url}/api/embeddings",
                json={"model": self.model, "prompt": text},
                timeout=self.timeout,
            )
            response.raise_for_status()
            
            embedding = np.array(response.json()["embedding"], dtype=np.float32)
            
            # Validate dimensions
            if embedding.shape[0] != 768:
                logger.error(f"Unexpected embedding dimension: {embedding.shape[0]}, expected 768")
                return None
            
            # Cache result
            self.cache[text_hash] = embedding
            
            # Log performance
            elapsed_ms = int((time.time() - start) * 1000)
            logger.info(f"Generated embedding in {elapsed_ms}ms (dimension={embedding.shape[0]})")
            
            return embedding
            
        except requests.exceptions.Timeout:
            logger.error(f"Embedding generation timed out after {self.timeout}s")
            return None
        except requests.exceptions.ConnectionError as e:
            logger.error(f"Failed to connect to Ollama: {str(e)}")
            return None
        except Exception as e:
            logger.error(f"Embedding generation failed: {type(e).__name__}: {str(e)}")
            return None
    
    def embed_batch(
        self,
        texts: List[str],
        batch_size: int = 10
    ) -> List[Optional[np.ndarray]]:
        """
        Generate embeddings for multiple texts efficiently.
        
        Args:
            texts: List of input texts
            batch_size: Number of texts to process per batch
            
        Returns:
            List of embeddings (768-dim arrays or None for failures)
            
        Validates: Requirement 3.3, 3.4
        """
        results = []
        total_batches = (len(texts) + batch_size - 1) // batch_size
        
        logger.info(f"Processing {len(texts)} texts in {total_batches} batches")
        
        for i in range(0, len(texts), batch_size):
            batch = texts[i:i+batch_size]
            batch_num = i // batch_size + 1
            
            logger.debug(f"Processing batch {batch_num}/{total_batches} ({len(batch)} texts)")
            
            for text in batch:
                results.append(self.embed_text(text))
        
        successful = sum(1 for r in results if r is not None)
        logger.info(f"Batch embedding complete: {successful}/{len(texts)} successful")
        
        return results
    
    def compute_similarity(self, vec1: np.ndarray, vec2: np.ndarray) -> float:
        """
        Compute cosine similarity between two vectors.
        
        Args:
            vec1: First embedding vector
            vec2: Second embedding vector
            
        Returns:
            Similarity score between 0.0 and 1.0
            
        Validates: Requirement 3.6, 3.7
        """
        try:
            # Normalize vectors
            vec1_norm = vec1 / np.linalg.norm(vec1)
            vec2_norm = vec2 / np.linalg.norm(vec2)
            
            # Compute cosine similarity
            similarity = np.dot(vec1_norm, vec2_norm)
            
            # Clamp to [0, 1] range
            return float(np.clip(similarity, 0.0, 1.0))
            
        except Exception as e:
            logger.error(f"Similarity computation failed: {type(e).__name__}: {str(e)}")
            return 0.0
    
    def clear_cache(self) -> None:
        """Clear the embedding cache."""
        cache_size = len(self.cache)
        self.cache.clear()
        logger.info(f"Cleared embedding cache ({cache_size} entries)")
    
    def get_cache_stats(self) -> Dict[str, int]:
        """
        Get cache statistics.
        
        Returns:
            Dictionary with cache size
        """
        return {
            "cache_size": len(self.cache),
        }


# Global singleton instance
_embedding_service_instance: Optional[EmbeddingService] = None


def get_embedding_service() -> EmbeddingService:
    """
    Get or create global EmbeddingService instance.
    
    Returns:
        EmbeddingService singleton instance
    """
    global _embedding_service_instance
    
    if _embedding_service_instance is None:
        _embedding_service_instance = EmbeddingService()
    
    return _embedding_service_instance
