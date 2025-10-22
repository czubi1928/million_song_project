"""Monitoring and metrics collection utilities."""
import functools
import logging
import time
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Callable

logger = logging.getLogger(__name__)


@dataclass
class Metric:
    """Represents a single metric measurement."""
    
    name: str
    value: float
    timestamp: datetime = field(default_factory=datetime.now)
    tags: dict[str, str] = field(default_factory=dict)
    
    def to_dict(self) -> dict[str, Any]:
        """Convert metric to dictionary."""
        return {
            'name': self.name,
            'value': self.value,
            'timestamp': self.timestamp.isoformat(),
            'tags': self.tags
        }


class MetricsCollector:
    """
    Collects and stores metrics for monitoring.
    
    Provides a simple interface for tracking application metrics
    like execution times, counts, and gauges.
    """
    
    def __init__(self):
        """Initialize metrics collector."""
        self.metrics: list[Metric] = []
        self.counters: dict[str, int] = defaultdict(int)
        self.gauges: dict[str, float] = {}
    
    def record(self, name: str, value: float, tags: dict[str, str] | None = None) -> None:
        """
        Record a metric.
        
        Args:
            name: Metric name.
            value: Metric value.
            tags: Optional tags for the metric.
        """
        metric = Metric(name=name, value=value, tags=tags or {})
        self.metrics.append(metric)
        logger.debug(f"Recorded metric: {name}={value}")
    
    def increment(self, name: str, value: int = 1, tags: dict[str, str] | None = None) -> None:
        """
        Increment a counter.
        
        Args:
            name: Counter name.
            value: Amount to increment by.
            tags: Optional tags.
        """
        self.counters[name] += value
        self.record(name, self.counters[name], tags)
    
    def gauge(self, name: str, value: float, tags: dict[str, str] | None = None) -> None:
        """
        Set a gauge value.
        
        Args:
            name: Gauge name.
            value: Gauge value.
            tags: Optional tags.
        """
        self.gauges[name] = value
        self.record(name, value, tags)
    
    def timing(self, name: str, duration: float, tags: dict[str, str] | None = None) -> None:
        """
        Record a timing metric.
        
        Args:
            name: Timing name.
            duration: Duration in seconds.
            tags: Optional tags.
        """
        self.record(f"{name}.duration", duration, tags)
    
    def get_metrics(self, limit: int | None = None) -> list[Metric]:
        """
        Get recorded metrics.
        
        Args:
            limit: Optional limit on number of metrics to return.
            
        Returns:
            List of metrics.
        """
        if limit:
            return self.metrics[-limit:]
        return self.metrics
    
    def clear(self) -> None:
        """Clear all metrics."""
        self.metrics.clear()
        self.counters.clear()
        self.gauges.clear()
    
    def summary(self) -> dict[str, Any]:
        """Get summary of all metrics."""
        return {
            'total_metrics': len(self.metrics),
            'counters': dict(self.counters),
            'gauges': dict(self.gauges),
            'latest_metrics': [m.to_dict() for m in self.metrics[-10:]]
        }


# Global metrics collector
_collector = MetricsCollector()


def get_metrics_collector() -> MetricsCollector:
    """Get the global metrics collector."""
    return _collector


def collect_metrics(metric_name: str | None = None, tags: dict[str, str] | None = None):
    """
    Decorator to collect metrics for a function.
    
    Args:
        metric_name: Optional metric name (defaults to function name).
        tags: Optional tags to attach to metrics.
        
    Example:
        >>> @collect_metrics(tags={'component': 'etl'})
        ... def process_data():
        ...     pass
    """
    def decorator(func: Callable) -> Callable:
        name = metric_name or f"{func.__module__}.{func.__qualname__}"
        
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            collector = get_metrics_collector()
            start_time = time.perf_counter()
            
            # Increment call count
            collector.increment(f"{name}.calls", tags=tags)
            
            try:
                result = func(*args, **kwargs)
                
                # Record success
                collector.increment(f"{name}.success", tags=tags)
                
                return result
            except Exception as e:
                # Record failure
                collector.increment(f"{name}.errors", tags=tags)
                collector.record(
                    f"{name}.error_type",
                    1,
                    tags={**(tags or {}), 'error_type': type(e).__name__}
                )
                raise
            finally:
                # Record execution time
                duration = time.perf_counter() - start_time
                collector.timing(name, duration, tags)
        
        return wrapper
    return decorator


def health_check() -> dict[str, Any]:
    """
    Perform health check.
    
    Returns:
        Health check status dictionary.
    """
    collector = get_metrics_collector()
    
    return {
        'status': 'healthy',
        'timestamp': datetime.now().isoformat(),
        'metrics_summary': collector.summary(),
        'checks': {
            'metrics_collector': 'ok',
            'python_runtime': 'ok',
        }
    }
