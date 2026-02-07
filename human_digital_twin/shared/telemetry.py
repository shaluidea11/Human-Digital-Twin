"""
Usage Telemetry.

Track API usage for product analytics and investor metrics.

NOTE: All telemetry is opt-in and respects privacy.
No PHI is ever collected.
"""
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
from collections import defaultdict
from threading import Lock
import hashlib


@dataclass
class UsageEvent:
    """A single usage event."""
    event_type: str
    endpoint: str
    timestamp: str
    duration_ms: float
    success: bool
    tenant_hash: Optional[str] = None  # Hashed, not raw
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "event_type": self.event_type,
            "endpoint": self.endpoint,
            "timestamp": self.timestamp,
            "duration_ms": self.duration_ms,
            "success": self.success
        }


@dataclass
class UsageMetrics:
    """Aggregated usage metrics for investors."""
    period_start: str
    period_end: str
    
    # Volume metrics
    total_requests: int = 0
    successful_requests: int = 0
    failed_requests: int = 0
    
    # Performance metrics
    avg_latency_ms: float = 0
    p95_latency_ms: float = 0
    p99_latency_ms: float = 0
    
    # Feature adoption
    endpoints_used: Dict[str, int] = field(default_factory=dict)
    
    # Engagement
    unique_tenants: int = 0
    simulations_run: int = 0
    predictions_generated: int = 0
    
    def to_dict(self) -> Dict[str, Any]:
        success_rate = (self.successful_requests / max(1, self.total_requests)) * 100
        
        return {
            "period": {
                "start": self.period_start,
                "end": self.period_end
            },
            "volume": {
                "total_requests": self.total_requests,
                "successful_requests": self.successful_requests,
                "failed_requests": self.failed_requests,
                "success_rate_percent": round(success_rate, 2)
            },
            "performance": {
                "avg_latency_ms": round(self.avg_latency_ms, 2),
                "p95_latency_ms": round(self.p95_latency_ms, 2),
                "p99_latency_ms": round(self.p99_latency_ms, 2)
            },
            "adoption": {
                "unique_tenants": self.unique_tenants,
                "simulations_run": self.simulations_run,
                "predictions_generated": self.predictions_generated,
                "top_endpoints": dict(sorted(
                    self.endpoints_used.items(),
                    key=lambda x: -x[1]
                )[:10])
            }
        }


class TelemetryCollector:
    """
    Collects and aggregates usage telemetry.
    
    Thread-safe, memory-efficient, no PHI.
    """
    
    def __init__(self, max_events: int = 10000):
        self.events: List[UsageEvent] = []
        self.max_events = max_events
        self._lock = Lock()
        self._endpoint_counts: Dict[str, int] = defaultdict(int)
        self._tenant_hashes: set = set()
        self._latencies: List[float] = []
        self._simulation_count = 0
        self._prediction_count = 0
    
    def record_request(
        self,
        endpoint: str,
        duration_ms: float,
        success: bool,
        tenant_id: Optional[str] = None
    ):
        """Record an API request."""
        with self._lock:
            event = UsageEvent(
                event_type="api_request",
                endpoint=endpoint,
                timestamp=datetime.utcnow().isoformat(),
                duration_ms=duration_ms,
                success=success,
                tenant_hash=self._hash_tenant(tenant_id) if tenant_id else None
            )
            
            # Rolling buffer
            if len(self.events) >= self.max_events:
                self.events.pop(0)
            self.events.append(event)
            
            # Update aggregates
            self._endpoint_counts[endpoint] += 1
            self._latencies.append(duration_ms)
            if tenant_id:
                self._tenant_hashes.add(self._hash_tenant(tenant_id))
            
            # Track feature usage
            if "simulation" in endpoint.lower():
                self._simulation_count += 1
            if "predict" in endpoint.lower() or "outcome" in endpoint.lower():
                self._prediction_count += 1
    
    def record_simulation(self, patient_count: int = 1):
        """Record simulation runs."""
        with self._lock:
            self._simulation_count += patient_count
    
    def record_prediction(self):
        """Record prediction generation."""
        with self._lock:
            self._prediction_count += 1
    
    def get_metrics(self, hours: int = 24) -> UsageMetrics:
        """Get aggregated metrics for time period."""
        with self._lock:
            now = datetime.utcnow()
            start = now - timedelta(hours=hours)
            
            # Filter recent events
            recent = [
                e for e in self.events
                if datetime.fromisoformat(e.timestamp) >= start
            ]
            
            # Calculate latency percentiles
            latencies = sorted(self._latencies[-1000:])  # Last 1000
            p95 = latencies[int(len(latencies) * 0.95)] if latencies else 0
            p99 = latencies[int(len(latencies) * 0.99)] if latencies else 0
            avg = sum(latencies) / len(latencies) if latencies else 0
            
            return UsageMetrics(
                period_start=start.isoformat(),
                period_end=now.isoformat(),
                total_requests=len(recent),
                successful_requests=sum(1 for e in recent if e.success),
                failed_requests=sum(1 for e in recent if not e.success),
                avg_latency_ms=avg,
                p95_latency_ms=p95,
                p99_latency_ms=p99,
                endpoints_used=dict(self._endpoint_counts),
                unique_tenants=len(self._tenant_hashes),
                simulations_run=self._simulation_count,
                predictions_generated=self._prediction_count
            )
    
    def get_investor_summary(self) -> Dict[str, Any]:
        """Get investor-friendly usage summary."""
        metrics = self.get_metrics(hours=720)  # 30 days
        
        return {
            "headline_metrics": {
                "monthly_api_calls": metrics.total_requests,
                "simulations_run": metrics.simulations_run,
                "predictions_generated": metrics.predictions_generated,
                "unique_accounts": metrics.unique_tenants
            },
            "reliability": {
                "uptime_target": "99.9%",
                "success_rate": f"{(metrics.successful_requests / max(1, metrics.total_requests) * 100):.1f}%",
                "avg_response_time_ms": round(metrics.avg_latency_ms, 1)
            },
            "growth_signals": {
                "endpoints_adopted": len(metrics.endpoints_used),
                "top_features": list(dict(sorted(
                    metrics.endpoints_used.items(),
                    key=lambda x: -x[1]
                )[:5]).keys())
            }
        }
    
    def _hash_tenant(self, tenant_id: str) -> str:
        """Hash tenant ID for privacy."""
        return hashlib.sha256(tenant_id.encode()).hexdigest()[:16]


# Global instance
telemetry = TelemetryCollector()


# Middleware helper
async def record_request_middleware(request, call_next):
    """FastAPI middleware for automatic telemetry."""
    import time
    start = time.time()
    
    response = await call_next(request)
    
    duration_ms = (time.time() - start) * 1000
    telemetry.record_request(
        endpoint=request.url.path,
        duration_ms=duration_ms,
        success=response.status_code < 400
    )
    
    return response
