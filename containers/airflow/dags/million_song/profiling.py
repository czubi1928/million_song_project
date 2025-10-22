"""Performance profiling utilities."""
import cProfile
import functools
import io
import logging
import pstats
import time
from pathlib import Path
from typing import Any, Callable

logger = logging.getLogger(__name__)


class PerformanceProfiler:
    """
    Performance profiler for analyzing code execution.
    
    Provides profiling capabilities with cProfile and memory profiling.
    """
    
    def __init__(self, output_dir: str | Path = "profiling_results"):
        """
        Initialize profiler.
        
        Args:
            output_dir: Directory to save profiling results.
        """
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.profiler = cProfile.Profile()
    
    def profile_function(
        self,
        func: Callable,
        *args,
        save_stats: bool = True,
        **kwargs
    ) -> tuple[Any, dict]:
        """
        Profile a function execution.
        
        Args:
            func: Function to profile.
            *args: Function arguments.
            save_stats: Whether to save profiling stats to file.
            **kwargs: Function keyword arguments.
            
        Returns:
            Tuple of (function result, profiling stats dict).
        """
        self.profiler.enable()
        start_time = time.perf_counter()
        
        try:
            result = func(*args, **kwargs)
        finally:
            end_time = time.perf_counter()
            self.profiler.disable()
        
        # Get stats
        stream = io.StringIO()
        stats = pstats.Stats(self.profiler, stream=stream)
        stats.strip_dirs()
        stats.sort_stats('cumulative')
        stats.print_stats(20)  # Top 20 functions
        
        stats_text = stream.getvalue()
        
        # Save to file
        if save_stats:
            filename = self.output_dir / f"{func.__name__}_{int(time.time())}.prof"
            stats.dump_stats(str(filename))
            logger.info(f"Saved profiling stats to {filename}")
            
            # Save readable format
            text_filename = filename.with_suffix('.txt')
            with text_filename.open('w') as f:
                f.write(stats_text)
        
        execution_time = end_time - start_time
        
        return result, {
            'execution_time': execution_time,
            'stats_text': stats_text,
            'function_name': func.__name__
        }
    
    def get_summary(self) -> dict[str, Any]:
        """Get profiling summary."""
        stream = io.StringIO()
        stats = pstats.Stats(self.profiler, stream=stream)
        stats.strip_dirs()
        stats.sort_stats('cumulative')
        stats.print_stats(10)
        
        return {
            'summary': stream.getvalue(),
            'total_calls': stats.total_calls,
            'primitive_calls': stats.prim_calls
        }


def profile(save_stats: bool = True, output_dir: str = "profiling_results"):
    """
    Decorator to profile function execution.
    
    Args:
        save_stats: Whether to save profiling stats.
        output_dir: Directory to save results.
        
    Example:
        >>> @profile()
        ... def heavy_computation():
        ...     pass
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            profiler = PerformanceProfiler(output_dir)
            result, stats = profiler.profile_function(
                func,
                *args,
                save_stats=save_stats,
                **kwargs
            )
            
            logger.info(
                f"Profiled {func.__name__}: "
                f"execution_time={stats['execution_time']:.3f}s"
            )
            
            return result
        
        return wrapper
    return decorator


class MemoryProfiler:
    """
    Memory profiling utilities.
    
    Tracks memory usage during code execution.
    """
    
    @staticmethod
    def get_memory_usage() -> dict[str, float]:
        """
        Get current memory usage.
        
        Returns:
            Dictionary with memory metrics in MB.
        """
        try:
            import os

            import psutil
            
            process = psutil.Process(os.getpid())
            mem_info = process.memory_info()
            
            return {
                'rss_mb': mem_info.rss / 1024 / 1024,  # Resident Set Size
                'vms_mb': mem_info.vms / 1024 / 1024,  # Virtual Memory Size
                'percent': process.memory_percent()
            }
        except ImportError:
            logger.warning("psutil not installed. Memory profiling unavailable.")
            return {}
    
    @staticmethod
    def profile_memory(func: Callable) -> Callable:
        """
        Decorator to profile memory usage.
        
        Example:
            >>> @MemoryProfiler.profile_memory
            ... def memory_intensive_function():
            ...     pass
        """
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            mem_before = MemoryProfiler.get_memory_usage()
            
            result = func(*args, **kwargs)
            
            mem_after = MemoryProfiler.get_memory_usage()
            
            if mem_before and mem_after:
                mem_delta = mem_after['rss_mb'] - mem_before['rss_mb']
                logger.info(
                    f"Memory usage for {func.__name__}: "
                    f"before={mem_before['rss_mb']:.2f}MB, "
                    f"after={mem_after['rss_mb']:.2f}MB, "
                    f"delta={mem_delta:.2f}MB"
                )
            
            return result
        
        return wrapper


def benchmark(iterations: int = 100):
    """
    Decorator to benchmark function execution.
    
    Args:
        iterations: Number of iterations to run.
        
    Example:
        >>> @benchmark(iterations=1000)
        ... def fast_function():
        ...     pass
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            times = []
            
            for _ in range(iterations):
                start = time.perf_counter()
                result = func(*args, **kwargs)
                end = time.perf_counter()
                times.append(end - start)
            
            avg_time = sum(times) / len(times)
            min_time = min(times)
            max_time = max(times)
            
            logger.info(
                f"Benchmark {func.__name__} ({iterations} iterations): "
                f"avg={avg_time*1000:.3f}ms, "
                f"min={min_time*1000:.3f}ms, "
                f"max={max_time*1000:.3f}ms"
            )
            
            return result
        
        return wrapper
    return decorator


def analyze_profiling_results(results_dir: str | Path) -> dict[str, Any]:
    """
    Analyze profiling results from directory.
    
    Args:
        results_dir: Directory containing profiling results.
        
    Returns:
        Analysis summary.
    """
    results_dir = Path(results_dir)
    
    if not results_dir.exists():
        return {'error': 'Results directory not found'}
    
    prof_files = list(results_dir.glob('*.prof'))
    
    if not prof_files:
        return {'error': 'No profiling results found'}
    
    # Analyze latest result
    latest_file = max(prof_files, key=lambda p: p.stat().st_mtime)
    
    stats = pstats.Stats(str(latest_file))
    stats.strip_dirs()
    stats.sort_stats('cumulative')
    
    stream = io.StringIO()
    stats.stream = stream
    stats.print_stats(20)
    
    return {
        'latest_file': str(latest_file),
        'total_files': len(prof_files),
        'total_calls': stats.total_calls,
        'primitive_calls': stats.prim_calls,
        'top_functions': stream.getvalue()
    }
