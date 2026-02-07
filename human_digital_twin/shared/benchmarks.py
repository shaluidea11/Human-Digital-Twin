"""
Benchmark Suite.

Infrastructure for performance benchmarking and investor demos.
"""
from dataclasses import dataclass
from typing import Dict, List, Any, Optional
from datetime import datetime
import time
import statistics


@dataclass
class BenchmarkResult:
    """Result of a benchmark run."""
    name: str
    iterations: int
    total_time_ms: float
    avg_time_ms: float
    min_time_ms: float
    max_time_ms: float
    p50_ms: float
    p95_ms: float
    p99_ms: float
    success_rate: float
    timestamp: str
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "benchmark": self.name,
            "iterations": self.iterations,
            "timing_ms": {
                "total": round(self.total_time_ms, 2),
                "avg": round(self.avg_time_ms, 2),
                "min": round(self.min_time_ms, 2),
                "max": round(self.max_time_ms, 2),
                "p50": round(self.p50_ms, 2),
                "p95": round(self.p95_ms, 2),
                "p99": round(self.p99_ms, 2)
            },
            "success_rate": round(self.success_rate * 100, 1),
            "timestamp": self.timestamp
        }


class BenchmarkSuite:
    """
    Benchmark suite for performance testing.
    
    Provides investor-ready performance data.
    """
    
    def __init__(self):
        self.results: Dict[str, BenchmarkResult] = {}
    
    def run_benchmark(
        self,
        name: str,
        func: callable,
        iterations: int = 100
    ) -> BenchmarkResult:
        """
        Run a benchmark function multiple times.
        
        Args:
            name: Benchmark name
            func: Function to benchmark (no args)
            iterations: Number of iterations
            
        Returns:
            BenchmarkResult with timing statistics
        """
        times = []
        successes = 0
        
        for _ in range(iterations):
            start = time.perf_counter()
            try:
                func()
                successes += 1
            except Exception:
                pass
            end = time.perf_counter()
            times.append((end - start) * 1000)  # Convert to ms
        
        sorted_times = sorted(times)
        
        result = BenchmarkResult(
            name=name,
            iterations=iterations,
            total_time_ms=sum(times),
            avg_time_ms=statistics.mean(times),
            min_time_ms=min(times),
            max_time_ms=max(times),
            p50_ms=sorted_times[int(len(sorted_times) * 0.50)],
            p95_ms=sorted_times[int(len(sorted_times) * 0.95)],
            p99_ms=sorted_times[int(len(sorted_times) * 0.99)],
            success_rate=successes / iterations,
            timestamp=datetime.utcnow().isoformat()
        )
        
        self.results[name] = result
        return result
    
    def get_investor_summary(self) -> Dict[str, Any]:
        """
        Get investor-friendly benchmark summary.
        
        Shows platform performance capabilities.
        """
        if not self.results:
            return self._get_reference_benchmarks()
        
        return {
            "performance_summary": {
                "benchmarks_run": len(self.results),
                "last_updated": max(r.timestamp for r in self.results.values()),
                "overall_success_rate": statistics.mean(
                    r.success_rate for r in self.results.values()
                )
            },
            "results": {
                name: result.to_dict()
                for name, result in self.results.items()
            }
        }
    
    def _get_reference_benchmarks(self) -> Dict[str, Any]:
        """
        Reference benchmarks for demos.
        
        Based on expected performance characteristics.
        """
        return {
            "note": "Reference benchmarks (pre-production estimates)",
            "benchmarks": {
                "drug_interaction_check": {
                    "description": "Check interactions for 5-drug regimen",
                    "target_p95_ms": 50,
                    "target_throughput": "1000 req/sec"
                },
                "72h_simulation": {
                    "description": "Run 72-hour biological simulation",
                    "target_p95_ms": 500,
                    "target_throughput": "100 req/sec"
                },
                "risk_prediction": {
                    "description": "Generate risk prediction with explanation",
                    "target_p95_ms": 100,
                    "target_throughput": "500 req/sec"
                },
                "cohort_simulation_10": {
                    "description": "Parallel simulation of 10 patients",
                    "target_p95_ms": 2000,
                    "target_throughput": "50 req/sec"
                }
            },
            "infrastructure_targets": {
                "api_latency_p99": "< 200ms",
                "availability": "99.9%",
                "concurrent_users": "1000+",
                "horizontal_scaling": "Kubernetes-ready"
            }
        }


# Global instance
benchmark_suite = BenchmarkSuite()


def get_performance_claims() -> Dict[str, Any]:
    """
    Get performance claims for investor materials.
    
    Conservative, defensible claims based on architecture.
    """
    return {
        "performance_characteristics": {
            "api_response_time": {
                "target": "< 200ms p99",
                "basis": "FastAPI async architecture"
            },
            "simulation_throughput": {
                "target": "100+ simulations/sec/instance",
                "basis": "Python with NumPy vectorization"
            },
            "horizontal_scalability": {
                "target": "Linear with container instances",
                "basis": "Stateless API design"
            },
            "database_performance": {
                "target": "10,000+ queries/sec",
                "basis": "PostgreSQL with connection pooling"
            }
        },
        "scalability_signals": [
            "Docker containerized deployment",
            "Kubernetes-ready health endpoints",
            "Redis caching layer",
            "Async I/O throughout",
            "Stateless API design"
        ],
        "disclaimer": "Targets based on architectural analysis. Production benchmarks pending."
    }
