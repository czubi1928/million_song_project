"""Structured logging utilities with context and performance tracking."""
import functools
import logging
import time
from contextlib import contextmanager
from typing import Any, Callable, Generator
from uuid import uuid4


class StructuredLogger:
    """
    Enhanced logger with structured logging capabilities.

    Adds context information and correlation IDs to log messages.
    """

    def __init__(self, name: str):
        """
        Initialize structured logger.

        Args:
            name: Logger name (typically __name__).
        """
        self.logger = logging.getLogger(name)
        self.context: dict[str, Any] = {}
        self.correlation_id: str | None = None

    def set_correlation_id(self, correlation_id: str | None = None) -> str:
        """
        Set correlation ID for request tracing.

        Args:
            correlation_id: Optional correlation ID. If not provided, generates UUID.

        Returns:
            The correlation ID that was set.
        """
        self.correlation_id = correlation_id or str(uuid4())
        return self.correlation_id

    def add_context(self, **kwargs: Any) -> None:
        """
        Add context to all subsequent log messages.

        Args:
            **kwargs: Key-value pairs to add to context.
        """
        self.context.update(kwargs)

    def clear_context(self) -> None:
        """Clear all context."""
        self.context.clear()
        self.correlation_id = None

    def _format_message(self, message: str, extra: dict[str, Any] | None = None) -> str:
        """
        Format message with context.

        Args:
            message: Base message.
            extra: Additional context for this message only.

        Returns:
            Formatted message with context.
        """
        parts = [message]

        # Add correlation ID if set
        if self.correlation_id:
            parts.append(f"[correlation_id={self.correlation_id}]")

        # Add persistent context
        if self.context:
            context_str = " ".join(f"{k}={v}" for k, v in self.context.items())
            parts.append(f"[{context_str}]")

        # Add extra context for this message
        if extra:
            extra_str = " ".join(f"{k}={v}" for k, v in extra.items())
            parts.append(f"[{extra_str}]")

        return " ".join(parts)

    def debug(self, message: str, **extra: Any) -> None:
        """Log debug message with context."""
        self.logger.debug(self._format_message(message, extra))

    def info(self, message: str, **extra: Any) -> None:
        """Log info message with context."""
        self.logger.info(self._format_message(message, extra))

    def warning(self, message: str, **extra: Any) -> None:
        """Log warning message with context."""
        self.logger.warning(self._format_message(message, extra))

    def error(self, message: str, **extra: Any) -> None:
        """Log error message with context."""
        self.logger.error(self._format_message(message, extra))

    def exception(self, message: str, **extra: Any) -> None:
        """Log exception with context and stack trace."""
        self.logger.exception(self._format_message(message, extra))

    @contextmanager
    def context_manager(self, **kwargs: Any) -> Generator[None, None, None]:
        """
        Context manager for temporary context.

        Args:
            **kwargs: Context to add temporarily.

        Example:
            >>> with logger.context_manager(user_id=123):
            ...      logger.info("Processing user")
        """
        # Save current context
        original_context = self.context.copy()

        # Add new context
        self.add_context(**kwargs)

        try:
            yield
        finally:
            # Restore original context
            self.context = original_context


def get_logger(name: str) -> StructuredLogger:
    """
    Get a structured logger instance.

    Args:
        name: Logger name (typically __name__).

    Returns:
        StructuredLogger instance.
    """
    return StructuredLogger(name)


def log_performance(logger: StructuredLogger | None = None):
    """
    Decorator to log function execution time.

    Args:
        logger: Optional logger to use. If not provided, creates one.

    Example:
        >>> @log_performance()
        ... def process_data():
        ...     pass
    """
    def decorator(func: Callable) -> Callable:
        nonlocal logger
        if logger is None:
            logger = get_logger(func.__module__)

        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            start_time = time.perf_counter()
            func_name = func.__qualname__

            logger.info(f"Starting {func_name}", args_count=len(args), kwargs_count=len(kwargs))

            try:
                result = func(*args, **kwargs)
                elapsed = time.perf_counter() - start_time
                logger.info(
                    f"Completed {func_name}",
                    duration_seconds=f"{elapsed:.3f}",
                    status="success"
                )
                return result
            except Exception as e:
                elapsed = time.perf_counter() - start_time
                logger.error(
                    f"Failed {func_name}",
                    duration_seconds=f"{elapsed:.3f}",
                    status="error",
                    error_type=type(e).__name__,
                    error_message=str(e)
                )
                raise

        return wrapper
    return decorator


@contextmanager
def log_execution_time(operation: str, logger: StructuredLogger) -> Generator[None, None, None]:
    """
    Context manager to log execution time of a code block.

    Args:
        operation: Name of the operation being timed.
        logger: Logger to use.

    Example:
        >>> with log_execution_time("data_processing", logger):
        ...     process_large_dataset()
    """
    start_time = time.perf_counter()
    logger.info(f"Starting {operation}")

    try:
        yield
    finally:
        elapsed = time.perf_counter() - start_time
        logger.info(f"Completed {operation}", duration_seconds=f"{elapsed:.3f}")


def configure_logging(
    level: int = logging.INFO,
    format_string: str | None = None,
    include_timestamp: bool = True
) -> None:
    """
    Configure logging for the application.

    Args:
        level: Logging level (default: INFO).
        format_string: Custom format string (optional).
        include_timestamp: Whether to include timestamp in logs.
    """
    if format_string is None:
        if include_timestamp:
            format_string = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        else:
            format_string = '%(name)s - %(levelname)s - %(message)s'

    logging.basicConfig(
        level=level,
        format=format_string,
        datefmt='%Y-%m-%d %H:%M:%S'
    )
