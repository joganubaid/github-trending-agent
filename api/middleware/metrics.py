"""
Prometheus Metrics Middleware
Exposes /metrics endpoint for Grafana dashboards
"""

import time
from typing import Callable
from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
import os

# Check if prometheus_client is available
try:
    from prometheus_client import Counter, Histogram, Gauge, generate_latest, CONTENT_TYPE_LATEST
    PROMETHEUS_AVAILABLE = True
except ImportError:
    PROMETHEUS_AVAILABLE = False


if PROMETHEUS_AVAILABLE:
    # Request metrics
    REQUEST_COUNT = Counter(
        'http_requests_total',
        'Total HTTP requests',
        ['method', 'endpoint', 'status_code']
    )
    
    REQUEST_LATENCY = Histogram(
        'http_request_duration_seconds',
        'HTTP request latency in seconds',
        ['method', 'endpoint'],
        buckets=[0.01, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0]
    )
    
    # Business metrics
    TRENDING_FETCH_COUNT = Counter(
        'trending_fetch_total',
        'Total trending fetches',
        ['language', 'since']
    )
    
    REPO_CLONE_COUNT = Counter(
        'repo_clone_total',
        'Total repository clones',
        ['status']
    )
    
    REPO_RUN_COUNT = Counter(
        'repo_run_total',
        'Total repository runs',
        ['project_type', 'status']
    )
    
    RUNNING_PROJECTS = Gauge(
        'running_projects_count',
        'Number of currently running projects'
    )
    
    CACHE_HITS = Counter(
        'cache_hits_total',
        'Cache hit count',
        ['cache_type']
    )
    
    CACHE_MISSES = Counter(
        'cache_misses_total',
        'Cache miss count',
        ['cache_type']
    )
    
    AI_SUMMARY_COUNT = Counter(
        'ai_summary_total',
        'AI summary generation count',
        ['source']  # ollama or rules
    )
    
    OLLAMA_AVAILABLE = Gauge(
        'ollama_available',
        'Whether Ollama is available (1=yes, 0=no)'
    )


class MetricsMiddleware(BaseHTTPMiddleware):
    """Middleware to track request metrics"""
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        if not PROMETHEUS_AVAILABLE:
            return await call_next(request)
        
        # Skip metrics endpoint itself
        if request.url.path == "/metrics":
            return await call_next(request)
        
        start_time = time.time()
        
        response = await call_next(request)
        
        # Record metrics
        duration = time.time() - start_time
        endpoint = self._normalize_endpoint(request.url.path)
        
        REQUEST_COUNT.labels(
            method=request.method,
            endpoint=endpoint,
            status_code=response.status_code
        ).inc()
        
        REQUEST_LATENCY.labels(
            method=request.method,
            endpoint=endpoint
        ).observe(duration)
        
        return response
    
    def _normalize_endpoint(self, path: str) -> str:
        """Normalize endpoint paths to reduce cardinality"""
        # Replace dynamic path segments
        parts = path.split('/')
        normalized = []
        for part in parts:
            if part and not part.startswith('api'):
                # Check if it looks like a dynamic segment (owner/repo)
                if '.' in part or len(part) > 20:
                    normalized.append('{param}')
                else:
                    normalized.append(part)
            else:
                normalized.append(part)
        return '/'.join(normalized) or '/'


def get_metrics() -> bytes:
    """Generate Prometheus metrics output"""
    if not PROMETHEUS_AVAILABLE:
        return b"# Prometheus client not installed\n"
    return generate_latest()


def get_metrics_content_type() -> str:
    """Get the content type for metrics response"""
    if not PROMETHEUS_AVAILABLE:
        return "text/plain"
    return CONTENT_TYPE_LATEST


# Helper functions to record business metrics
def record_trending_fetch(language: str = None, since: str = "daily"):
    """Record a trending fetch"""
    if PROMETHEUS_AVAILABLE:
        TRENDING_FETCH_COUNT.labels(
            language=language or "all",
            since=since
        ).inc()


def record_clone(status: str):
    """Record a clone operation"""
    if PROMETHEUS_AVAILABLE:
        REPO_CLONE_COUNT.labels(status=status).inc()


def record_run(project_type: str, status: str):
    """Record a run operation"""
    if PROMETHEUS_AVAILABLE:
        REPO_RUN_COUNT.labels(
            project_type=project_type,
            status=status
        ).inc()


def set_running_projects(count: int):
    """Set the number of running projects"""
    if PROMETHEUS_AVAILABLE:
        RUNNING_PROJECTS.set(count)


def record_cache_hit(cache_type: str = "trending"):
    """Record a cache hit"""
    if PROMETHEUS_AVAILABLE:
        CACHE_HITS.labels(cache_type=cache_type).inc()


def record_cache_miss(cache_type: str = "trending"):
    """Record a cache miss"""
    if PROMETHEUS_AVAILABLE:
        CACHE_MISSES.labels(cache_type=cache_type).inc()


def record_ai_summary(source: str):
    """Record AI summary generation"""
    if PROMETHEUS_AVAILABLE:
        AI_SUMMARY_COUNT.labels(source=source).inc()


def set_ollama_status(available: bool):
    """Set Ollama availability status"""
    if PROMETHEUS_AVAILABLE:
        OLLAMA_AVAILABLE.set(1 if available else 0)
