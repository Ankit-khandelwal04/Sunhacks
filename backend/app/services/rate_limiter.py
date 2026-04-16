"""
Rate Limiter Service for AI Governance Platform v4.1.
Implements sliding window rate limiting per agent.

Features:
- Sliding window algorithm (100 requests/60 seconds per agent)
- Memory-efficient with automatic cleanup
- Configurable limits via environment variables
- Fast checks (<5ms)

Performance: <5ms per check
"""

import os
import sys
import time
from collections import deque
from datetime import datetime, timedelta
from typing import Dict, Tuple


class RateLimiter:
    """Service for rate limiting agent requests using sliding window algorithm."""
    
    def __init__(self):
        """Initialize Rate Limiter with configuration."""
        self.rate_limit = int(os.getenv("OLLAMA_RATE_LIMIT", "100"))
        self.window_seconds = int(os.getenv("OLLAMA_RATE_WINDOW", "60"))
        
        # Store request timestamps per agent_id
        # Format: {agent_id: deque([timestamp1, timestamp2, ...])}
        self._request_history: Dict[str, deque] = {}
        
        # Memory management threshold (10MB)
        self._max_memory_bytes = 10 * 1024 * 1024
    
    def check_limit(self, agent_id: str) -> Tuple[bool, int]:
        """
        Check if agent has exceeded rate limit.
        
        Args:
            agent_id: Identifier for the agent making the request
        
        Returns:
            Tuple of (allowed, retry_after)
            - allowed: True if request is allowed, False if rate limited
            - retry_after: Seconds to wait before retry (0 if allowed)
        
        Performance: <5ms per check
        """
        start_time = time.time()
        
        current_time = datetime.now()
        window_start = current_time - timedelta(seconds=self.window_seconds)
        
        # Initialize history for new agent
        if agent_id not in self._request_history:
            self._request_history[agent_id] = deque()
        
        history = self._request_history[agent_id]
        
        # Remove timestamps outside the sliding window
        while history and history[0] < window_start:
            history.popleft()
        
        # Check if limit exceeded
        request_count = len(history)
        
        if request_count >= self.rate_limit:
            # Calculate retry_after based on oldest request in window
            if history:
                oldest_request = history[0]
                retry_after = int((oldest_request + timedelta(seconds=self.window_seconds) - current_time).total_seconds())
                retry_after = max(1, retry_after)  # At least 1 second
            else:
                retry_after = self.window_seconds
            
            elapsed_ms = int((time.time() - start_time) * 1000)
            if elapsed_ms > 5:
                print(f"[RateLimiter] Warning: check_limit took {elapsed_ms}ms (target: <5ms)")
            
            return False, retry_after
        
        # Add current request to history
        history.append(current_time)
        
        # Periodic memory cleanup
        self._cleanup_if_needed()
        
        elapsed_ms = int((time.time() - start_time) * 1000)
        if elapsed_ms > 5:
            print(f"[RateLimiter] Warning: check_limit took {elapsed_ms}ms (target: <5ms)")
        
        return True, 0
    
    def get_remaining_requests(self, agent_id: str) -> int:
        """
        Get number of remaining requests for agent in current window.
        
        Args:
            agent_id: Identifier for the agent
        
        Returns:
            Number of requests remaining before rate limit
        """
        if agent_id not in self._request_history:
            return self.rate_limit
        
        current_time = datetime.now()
        window_start = current_time - timedelta(seconds=self.window_seconds)
        
        history = self._request_history[agent_id]
        
        # Count requests in current window
        request_count = sum(1 for ts in history if ts >= window_start)
        
        return max(0, self.rate_limit - request_count)
    
    def reset_agent(self, agent_id: str) -> bool:
        """
        Reset rate limit history for a specific agent.
        
        Args:
            agent_id: Identifier for the agent
        
        Returns:
            True if agent history was reset, False if agent not found
        """
        if agent_id in self._request_history:
            del self._request_history[agent_id]
            return True
        return False
    
    def get_stats(self) -> Dict:
        """
        Get rate limiter statistics.
        
        Returns:
            Dict with:
                - total_agents: Number of agents being tracked
                - memory_usage_bytes: Approximate memory usage
                - rate_limit: Configured rate limit
                - window_seconds: Configured window size
        """
        # Estimate memory usage
        memory_bytes = sys.getsizeof(self._request_history)
        for agent_id, history in self._request_history.items():
            memory_bytes += sys.getsizeof(agent_id)
            memory_bytes += sys.getsizeof(history)
            memory_bytes += sum(sys.getsizeof(ts) for ts in history)
        
        return {
            "total_agents": len(self._request_history),
            "memory_usage_bytes": memory_bytes,
            "rate_limit": self.rate_limit,
            "window_seconds": self.window_seconds
        }
    
    def _cleanup_if_needed(self) -> None:
        """
        Clean up old request history if memory usage exceeds threshold.
        Removes agents with no recent requests.
        """
        stats = self.get_stats()
        
        if stats["memory_usage_bytes"] > self._max_memory_bytes:
            print(f"[RateLimiter] Memory threshold exceeded ({stats['memory_usage_bytes']} bytes), cleaning up...")
            
            current_time = datetime.now()
            cleanup_threshold = current_time - timedelta(seconds=self.window_seconds * 2)
            
            # Remove agents with no recent requests
            agents_to_remove = []
            for agent_id, history in self._request_history.items():
                if not history or history[-1] < cleanup_threshold:
                    agents_to_remove.append(agent_id)
            
            for agent_id in agents_to_remove:
                del self._request_history[agent_id]
            
            print(f"[RateLimiter] Cleaned up {len(agents_to_remove)} inactive agents")
    
    def clear_all(self) -> None:
        """Clear all rate limit history (for testing/admin purposes)."""
        self._request_history.clear()


# Singleton instance
_rate_limiter = None

def get_rate_limiter() -> RateLimiter:
    """Get singleton rate limiter instance."""
    global _rate_limiter
    if _rate_limiter is None:
        _rate_limiter = RateLimiter()
    return _rate_limiter
