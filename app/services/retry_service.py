# app/services/retry_service.py

import time
import logging
import functools
from typing import Callable, Optional, Tuple, Type

logger = logging.getLogger(__name__)


class CircuitBreaker:

    CLOSED = "closed"
    OPEN = "open"
    HALF_OPEN = "half_open"

    def __init__(
        self,
        failure_threshold: int = 5,
        recovery_timeout: float = 60.0,
        name: str = "default",
    ):
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.name = name
        self._state = self.CLOSED
        self._failure_count = 0
        self._last_failure_time: float = 0

    @property
    def state(self) -> str:
        if self._state == self.OPEN:
            if time.monotonic() - self._last_failure_time >= self.recovery_timeout:
                self._state = self.HALF_OPEN
        return self._state

    def record_success(self):
        self._failure_count = 0
        self._state = self.CLOSED

    def record_failure(self):
        self._failure_count += 1
        self._last_failure_time = time.monotonic()
        if self._failure_count >= self.failure_threshold:
            self._state = self.OPEN
            logger.warning(
                "Circuit breaker '%s' OPENED after %d failures",
                self.name,
                self._failure_count,
            )

    def allow_request(self) -> bool:
        current = self.state
        return current in (self.CLOSED, self.HALF_OPEN)


_circuit_breakers: dict = {}


def get_circuit_breaker(name: str, **kwargs) -> CircuitBreaker:
    if name not in _circuit_breakers:
        _circuit_breakers[name] = CircuitBreaker(name=name, **kwargs)
    return _circuit_breakers[name]


def retry_with_backoff(
    max_retries: int = 3,
    base_delay: float = 1.0,
    max_delay: float = 30.0,
    retryable_exceptions: Tuple[Type[Exception], ...] = (Exception,),
    circuit_breaker_name: Optional[str] = None,
):
    def decorator(func: Callable):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            cb = (
                get_circuit_breaker(circuit_breaker_name)
                if circuit_breaker_name
                else None
            )

            if cb and not cb.allow_request():
                logger.warning(
                    "Circuit breaker '%s' is OPEN, skipping %s",
                    circuit_breaker_name,
                    func.__name__,
                )
                raise RuntimeError(
                    f"Service temporarily unavailable (circuit breaker: {circuit_breaker_name})"
                )

            last_exc = None
            for attempt in range(max_retries + 1):
                try:
                    result = func(*args, **kwargs)
                    if cb:
                        cb.record_success()
                    return result
                except retryable_exceptions as exc:
                    last_exc = exc
                    if attempt < max_retries:
                        delay = min(base_delay * (2 ** attempt), max_delay)
                        logger.warning(
                            "Retry %d/%d for %s: %s (waiting %.1fs)",
                            attempt + 1,
                            max_retries,
                            func.__name__,
                            exc,
                            delay,
                        )
                        time.sleep(delay)
                    else:
                        if cb:
                            cb.record_failure()
                        logger.error(
                            "All %d retries exhausted for %s: %s",
                            max_retries,
                            func.__name__,
                            exc,
                        )

            raise last_exc  # type: ignore[misc]

        return wrapper

    return decorator
