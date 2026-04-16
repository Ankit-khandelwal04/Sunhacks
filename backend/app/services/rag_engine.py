"""
RAG Engine Service for AI Governance Platform v4.1.
Provides semantic policy retrieval using embeddings for intelligent governance decisions.

Features:
- Top-k policy retrieval based on semantic similarity
- Query result caching with TTL
- Governance prompt building with RAG injection
- Performance optimized for <200ms retrieval on 1000 policies
"""

import hashlib
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple

from sqlalchemy.orm import Session
from sqlalchemy import text

from app.db.session import SessionLocal
from app.models.policy_embedding import PolicyEmbedding
from app.services.embedding_service import EmbeddingService
from app.core.config import POLICY_DB_TABLE


class RAGEngine:
    """RAG Engine for semantic policy retrieval and prompt enhancement."""
    
    def __init__(self):
        self.embedding_service = EmbeddingService()
        self._cache: Dict[str, Tuple[List[Dict], datetime]] = {}
        self._cache_ttl_seconds = 300  # 5 minutes
    
    def find_similar_policies(
        self,
        query: str,
        top_k: int = 3,
        similarity_threshold: float = 0.5,
        db: Optional[Session] = None
    ) -> List[Dict]:
        """
        Find top-k most similar policies to the query using semantic search.
        
        Args:
            query: User input text to find similar policies for
            top_k: Number of top results to return (default: 3)
            similarity_threshold: Minimum similarity score (0.0-1.0, default: 0.5)
            db: Optional database session (creates new if not provided)
        
        Returns:
            List of policy dicts with similarity scores, sorted by similarity descending.
            Each dict contains: id, name, raw_policy, constraint, similarity_score
        
        Performance: <200ms for 1000 policies
        """
        start_time = time.time()
        
        # Check cache
        cache_key = self._get_cache_key(query, top_k, similarity_threshold)
        cached_result = self._get_from_cache(cache_key)
        if cached_result is not None:
            return cached_result
        
        # Generate query embedding
        query_embedding = self.embedding_service.embed_text(query)
        if query_embedding is None:
            # Embedding failed, return empty results
            return []
        
        # Get database session
        should_close = False
        if db is None:
            db = SessionLocal()
            should_close = True
        
        try:
            # Fetch all active policies with embeddings using raw SQL
            # Since nl_policies is managed via raw SQL, we need to query it directly
            query_sql = text(f"""
                SELECT 
                    p.id, p.name, p.raw_policy, p.constraint_, p.severity, p.description,
                    e.embedding
                FROM {POLICY_DB_TABLE} p
                INNER JOIN policy_embeddings e ON p.id = e.policy_id
                WHERE p.active = 1
            """)
            
            result = db.execute(query_sql)
            policies_with_embeddings = result.fetchall()
            
            # Compute similarities
            results = []
            for row in policies_with_embeddings:
                # Get embedding from PolicyEmbedding record
                embedding_record = db.query(PolicyEmbedding).filter(
                    PolicyEmbedding.policy_id == row.id
                ).first()
                
                if embedding_record is None:
                    continue
                    
                policy_embedding = embedding_record.get_embedding_vector()
                if policy_embedding is None:
                    continue
                
                similarity = self.embedding_service.compute_similarity(
                    query_embedding,
                    policy_embedding
                )
                
                # Filter by threshold
                if similarity >= similarity_threshold:
                    results.append({
                        "id": row.id,
                        "name": row.name,
                        "raw_policy": row.raw_policy,
                        "constraint": row.constraint_,
                        "severity": row.severity,
                        "description": row.description,
                        "similarity_score": round(similarity, 3)
                    })
            
            # Sort by similarity descending and take top-k
            results.sort(key=lambda x: x["similarity_score"], reverse=True)
            results = results[:top_k]
            
            # Cache results
            self._add_to_cache(cache_key, results)
            
            elapsed_ms = int((time.time() - start_time) * 1000)
            if elapsed_ms > 200:
                print(f"[RAGEngine] Warning: find_similar_policies took {elapsed_ms}ms (target: <200ms)")
            
            return results
            
        finally:
            if should_close:
                db.close()
    
    def build_governance_prompt(
        self,
        user_input: str,
        base_prompt: str,
        enable_rag: bool = True,
        max_tokens: int = 4096,
        db: Optional[Session] = None
    ) -> Dict:
        """
        Build governance prompt with optional RAG policy injection.
        
        Args:
            user_input: The user's input text
            base_prompt: Base prompt template
            enable_rag: Whether to inject RAG policies (default: True)
            max_tokens: Maximum token limit for prompt (default: 4096)
            db: Optional database session
        
        Returns:
            Dict with:
                - prompt: Final prompt with RAG injection (if enabled)
                - rag_policies: List of injected policies (empty if RAG disabled)
                - rag_enabled: Whether RAG was used
                - truncated: Whether policies were truncated to fit token limit
        """
        if not enable_rag:
            return {
                "prompt": base_prompt,
                "rag_policies": [],
                "rag_enabled": False,
                "truncated": False
            }
        
        try:
            # Find similar policies
            similar_policies = self.find_similar_policies(
                user_input,
                top_k=3,
                similarity_threshold=0.5,
                db=db
            )
            
            if not similar_policies:
                # No similar policies found, return base prompt
                return {
                    "prompt": base_prompt,
                    "rag_policies": [],
                    "rag_enabled": True,
                    "truncated": False
                }
            
            # Build RAG context section
            rag_context = "\n\n=== RELEVANT GOVERNANCE POLICIES ===\n"
            truncated = False
            
            for i, policy in enumerate(similar_policies, 1):
                policy_text = (
                    f"{i}. {policy['name']} (similarity: {policy['similarity_score']})\n"
                    f"   Policy: {policy['raw_policy']}\n"
                    f"   Constraint: {policy['constraint']}\n"
                    f"   Severity: {policy['severity']}\n"
                )
                
                # Simple token estimation (4 chars ≈ 1 token)
                estimated_tokens = len(base_prompt + rag_context + policy_text) // 4
                
                if estimated_tokens > max_tokens:
                    # Truncate policy text to fit
                    available_chars = (max_tokens * 4) - len(base_prompt + rag_context)
                    if available_chars > 100:  # Only add if meaningful space left
                        truncated_policy = policy['raw_policy'][:available_chars - 50] + "..."
                        policy_text = (
                            f"{i}. {policy['name']} (similarity: {policy['similarity_score']})\n"
                            f"   Policy: {truncated_policy}\n"
                            f"   Constraint: {policy['constraint']}\n"
                        )
                        rag_context += policy_text
                        truncated = True
                    break
                
                rag_context += policy_text
            
            rag_context += "=== END POLICIES ===\n\n"
            
            # Inject RAG context into prompt
            # Insert after any existing context section or at the beginning
            if "[Context:" in base_prompt:
                # Insert after context
                parts = base_prompt.split("]", 1)
                enhanced_prompt = parts[0] + "]" + rag_context + (parts[1] if len(parts) > 1 else "")
            else:
                # Prepend to prompt
                enhanced_prompt = rag_context + base_prompt
            
            return {
                "prompt": enhanced_prompt,
                "rag_policies": similar_policies,
                "rag_enabled": True,
                "truncated": truncated
            }
            
        except Exception as e:
            # RAG failure - gracefully fallback to base prompt
            print(f"[RAGEngine] Error building governance prompt: {e}")
            return {
                "prompt": base_prompt,
                "rag_policies": [],
                "rag_enabled": False,
                "truncated": False,
                "error": str(e)
            }
    
    def generate_policy_embedding(
        self,
        policy_id: str,
        policy_text: str,
        db: Optional[Session] = None
    ) -> bool:
        """
        Generate and store embedding for a policy.
        Called when policies are created or updated.
        
        Args:
            policy_id: ID of the policy
            policy_text: Text to generate embedding from (usually raw_policy)
            db: Optional database session
        
        Returns:
            True if successful, False otherwise
        """
        try:
            # Generate embedding
            embedding_vector = self.embedding_service.embed_text(policy_text)
            if embedding_vector is None:
                print(f"[RAGEngine] Failed to generate embedding for policy {policy_id}")
                return False
            
            # Get database session
            should_close = False
            if db is None:
                db = SessionLocal()
                should_close = True
            
            try:
                # Check if embedding already exists
                existing = db.query(PolicyEmbedding).filter(
                    PolicyEmbedding.policy_id == policy_id
                ).first()
                
                if existing:
                    # Update existing embedding
                    existing.set_embedding_vector(embedding_vector)
                    existing.embedding_model = self.embedding_service.embedding_model
                else:
                    # Create new embedding
                    new_embedding = PolicyEmbedding(
                        policy_id=policy_id,
                        embedding_model=self.embedding_service.embedding_model
                    )
                    new_embedding.set_embedding_vector(embedding_vector)
                    db.add(new_embedding)
                
                db.commit()
                
                # Clear cache since policy embeddings changed
                self._clear_cache()
                
                return True
                
            finally:
                if should_close:
                    db.close()
                    
        except Exception as e:
            print(f"[RAGEngine] Error generating policy embedding: {e}")
            return False
    
    # Cache management
    
    def _get_cache_key(self, query: str, top_k: int, threshold: float) -> str:
        """Generate cache key from query parameters."""
        key_str = f"{query}|{top_k}|{threshold}"
        return hashlib.sha256(key_str.encode()).hexdigest()[:16]
    
    def _get_from_cache(self, cache_key: str) -> Optional[List[Dict]]:
        """Retrieve from cache if not expired."""
        if cache_key in self._cache:
            results, timestamp = self._cache[cache_key]
            if datetime.now() - timestamp < timedelta(seconds=self._cache_ttl_seconds):
                return results
            else:
                # Expired, remove from cache
                del self._cache[cache_key]
        return None
    
    def _add_to_cache(self, cache_key: str, results: List[Dict]) -> None:
        """Add results to cache with current timestamp."""
        self._cache[cache_key] = (results, datetime.now())
        
        # Simple cache size management - keep last 100 entries
        if len(self._cache) > 100:
            # Remove oldest entries
            sorted_keys = sorted(
                self._cache.keys(),
                key=lambda k: self._cache[k][1]
            )
            for key in sorted_keys[:20]:  # Remove oldest 20
                del self._cache[key]
    
    def _clear_cache(self) -> None:
        """Clear all cached results."""
        self._cache.clear()


# Singleton instance
_rag_engine = None

def get_rag_engine() -> RAGEngine:
    """Get singleton RAG engine instance."""
    global _rag_engine
    if _rag_engine is None:
        _rag_engine = RAGEngine()
    return _rag_engine
