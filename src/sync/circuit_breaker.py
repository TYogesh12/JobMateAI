import time
import logging
from typing import Callable, Any

logger = logging.getLogger("sync.circuit_breaker")

class CircuitBreakerOpenException(Exception):
    """Raised when the circuit breaker is OPEN and rejects calls."""
    pass

class CircuitBreaker:
    """
    Guards external API calls (e.g. Notion API) against cascading failures during outages.
    States:
      - CLOSED: Normal operation.
      - OPEN: Outage detected; calls fail immediately to protect the system.
      - HALF-OPEN: Testing if service recovered after reset_timeout.
    """
    def __init__(self, failure_threshold: int = 4, recovery_timeout: float = 60.0):
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.state = "CLOSED"
        self.failure_count = 0
        self.last_failure_time = 0.0

    async def call(self, async_func: Callable, *args, **kwargs) -> Any:
        now = time.time()
        
        # Check if OPEN state has expired and should transition to HALF-OPEN
        if self.state == "OPEN":
            if now - self.last_failure_time > self.recovery_timeout:
                logger.info("Circuit Breaker transitioned to HALF-OPEN. Probing target service...")
                self.state = "HALF-OPEN"
            else:
                logger.warning("Circuit Breaker is OPEN. Skipping request to prevent cascading timeout.")
                raise CircuitBreakerOpenException("Target service is currently unavailable (Circuit Breaker OPEN)")

        try:
            result = await async_func(*args, **kwargs)
            self._on_success()
            return result
        except Exception as e:
            self._on_failure(e)
            raise e

    def _on_success(self):
        if self.state == "HALF-OPEN":
            logger.info("Probe succeeded. Circuit Breaker reset to CLOSED.")
        self.state = "CLOSED"
        self.failure_count = 0

    def _on_failure(self, error: Exception):
        self.failure_count += 1
        self.last_failure_time = time.time()
        logger.warning(f"Circuit Breaker registered failure ({self.failure_count}/{self.failure_threshold}): {error}")
        
        if self.failure_count >= self.failure_threshold:
            self.state = "OPEN"
            logger.error(f"Failure threshold reached! Circuit Breaker TRIPPED to OPEN for {self.recovery_timeout}s.")

# Global instance for Notion
notion_circuit_breaker = CircuitBreaker(failure_threshold=4, recovery_timeout=60.0)
