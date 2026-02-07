"""
Cohort Simulation Service.

Enables running simulations on N twins simultaneously.
Same logic, different parameters.

Used for:
- Virtual clinical trials
- Business demos
- Population-level analysis
"""
import asyncio
import logging
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any
from datetime import datetime
from uuid import uuid4
from concurrent.futures import ThreadPoolExecutor
import copy

from human_digital_twin.biological_simulation import BiologicalSimulator
from human_digital_twin.biological_simulation.simulator import DrugDose, SimulationResult
from human_digital_twin.shared.scalable_config import scalable_settings

logger = logging.getLogger(__name__)


@dataclass
class TwinSimulationInput:
    """Input for a single twin in a cohort."""
    twin_id: str
    drugs: List[DrugDose]
    baseline_vitals: Dict[str, float]
    patient_age: float
    patient_conditions: List[str]
    egfr: Optional[float] = None


@dataclass
class CohortSimulationConfig:
    """Configuration for a cohort simulation."""
    cohort_id: str
    name: str
    description: Optional[str] = None
    
    # Shared simulation parameters
    duration_hours: float = 72.0
    time_step_hours: float = 1.0
    
    # Execution settings
    parallel_workers: int = field(default_factory=lambda: scalable_settings.cohort_parallel_workers)
    batch_size: int = field(default_factory=lambda: scalable_settings.cohort_batch_size)
    
    # Metadata
    created_at: datetime = field(default_factory=datetime.utcnow)
    created_by: Optional[str] = None
    organization_id: Optional[str] = None
    project_id: Optional[str] = None


@dataclass
class TwinSimulationOutput:
    """Output for a single twin simulation."""
    twin_id: str
    success: bool
    result: Optional[SimulationResult] = None
    error: Optional[str] = None
    execution_time_ms: float = 0.0


@dataclass
class CohortSimulationResult:
    """Complete cohort simulation result."""
    cohort_id: str
    config: CohortSimulationConfig
    
    # Results
    total_twins: int
    successful_twins: int
    failed_twins: int
    
    twin_results: List[TwinSimulationOutput]
    
    # Aggregate statistics
    aggregate_stats: Dict[str, Any]
    
    # Timing
    start_time: datetime
    end_time: datetime
    total_execution_time_seconds: float
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to serializable dictionary."""
        return {
            "cohort_id": self.cohort_id,
            "config": {
                "name": self.config.name,
                "duration_hours": self.config.duration_hours,
                "batch_size": self.config.batch_size
            },
            "summary": {
                "total_twins": self.total_twins,
                "successful_twins": self.successful_twins,
                "failed_twins": self.failed_twins,
                "success_rate": self.successful_twins / self.total_twins if self.total_twins > 0 else 0
            },
            "aggregate_stats": self.aggregate_stats,
            "timing": {
                "start_time": self.start_time.isoformat(),
                "end_time": self.end_time.isoformat(),
                "total_seconds": self.total_execution_time_seconds
            }
        }


class CohortSimulationService:
    """
    Service for running simulations on multiple twins.
    
    Features:
    - Parallel execution
    - Batch processing
    - Aggregate statistics
    - Progress tracking
    """
    
    def __init__(self, max_workers: Optional[int] = None):
        self.max_workers = max_workers or scalable_settings.cohort_parallel_workers
        self.max_cohort_size = scalable_settings.cohort_max_twins
    
    async def run_cohort_simulation(
        self,
        config: CohortSimulationConfig,
        twins: List[TwinSimulationInput],
        progress_callback: Optional[callable] = None
    ) -> CohortSimulationResult:
        """
        Run simulation on a cohort of twins.
        
        Args:
            config: Cohort simulation configuration
            twins: List of twin inputs
            progress_callback: Optional callback(completed, total) for progress
            
        Returns:
            CohortSimulationResult with all results and statistics
        """
        start_time = datetime.utcnow()
        
        # Validate cohort size
        if len(twins) > self.max_cohort_size:
            raise ValueError(f"Cohort size {len(twins)} exceeds maximum {self.max_cohort_size}")
        
        logger.info(f"Starting cohort simulation {config.cohort_id} with {len(twins)} twins")
        
        # Process in batches
        results: List[TwinSimulationOutput] = []
        completed = 0
        
        for batch_start in range(0, len(twins), config.batch_size):
            batch = twins[batch_start:batch_start + config.batch_size]
            
            # Run batch in parallel
            batch_results = await self._run_batch(batch, config)
            results.extend(batch_results)
            
            completed += len(batch)
            if progress_callback:
                progress_callback(completed, len(twins))
            
            logger.info(f"Cohort {config.cohort_id}: {completed}/{len(twins)} completed")
        
        end_time = datetime.utcnow()
        
        # Calculate aggregate statistics
        successful_results = [r for r in results if r.success]
        aggregate_stats = self._calculate_aggregate_stats(successful_results)
        
        return CohortSimulationResult(
            cohort_id=config.cohort_id,
            config=config,
            total_twins=len(twins),
            successful_twins=len(successful_results),
            failed_twins=len(twins) - len(successful_results),
            twin_results=results,
            aggregate_stats=aggregate_stats,
            start_time=start_time,
            end_time=end_time,
            total_execution_time_seconds=(end_time - start_time).total_seconds()
        )
    
    async def _run_batch(
        self,
        batch: List[TwinSimulationInput],
        config: CohortSimulationConfig
    ) -> List[TwinSimulationOutput]:
        """Run a batch of simulations in parallel."""
        
        tasks = [
            self._run_single_simulation(twin, config)
            for twin in batch
        ]
        
        return await asyncio.gather(*tasks)
    
    async def _run_single_simulation(
        self,
        twin: TwinSimulationInput,
        config: CohortSimulationConfig
    ) -> TwinSimulationOutput:
        """Run simulation for a single twin."""
        import time
        
        start_time = time.time()
        
        try:
            simulator = BiologicalSimulator(time_step_hours=config.time_step_hours)
            
            result = simulator.run_simulation(
                drugs=twin.drugs,
                baseline_vitals=twin.baseline_vitals,
                patient_age=twin.patient_age,
                patient_conditions=twin.patient_conditions,
                egfr=twin.egfr,
                duration_hours=config.duration_hours,
                patient_id=twin.twin_id
            )
            
            execution_time = (time.time() - start_time) * 1000
            
            return TwinSimulationOutput(
                twin_id=twin.twin_id,
                success=True,
                result=result,
                execution_time_ms=execution_time
            )
        
        except Exception as e:
            execution_time = (time.time() - start_time) * 1000
            logger.error(f"Simulation failed for twin {twin.twin_id}: {str(e)}")
            
            return TwinSimulationOutput(
                twin_id=twin.twin_id,
                success=False,
                error=str(e),
                execution_time_ms=execution_time
            )
    
    def _calculate_aggregate_stats(
        self,
        results: List[TwinSimulationOutput]
    ) -> Dict[str, Any]:
        """Calculate aggregate statistics across all successful simulations."""
        if not results:
            return {"error": "No successful simulations"}
        
        # Collect metrics
        max_risks = []
        critical_event_counts = []
        final_vitals: Dict[str, List[float]] = {}
        convergence_times = []
        
        for output in results:
            if output.result:
                max_risks.append(output.result.max_risk_score)
                critical_event_counts.append(len(output.result.critical_events))
                
                if output.result.convergence_hour:
                    convergence_times.append(output.result.convergence_hour)
                
                if output.result.final_state:
                    for key, value in output.result.final_state.vitals.items():
                        if key not in final_vitals:
                            final_vitals[key] = []
                        final_vitals[key].append(value)
        
        # Calculate statistics
        def calc_stats(values: List[float]) -> Dict[str, float]:
            if not values:
                return {}
            sorted_vals = sorted(values)
            n = len(sorted_vals)
            return {
                "mean": sum(values) / n,
                "min": min(values),
                "max": max(values),
                "median": sorted_vals[n // 2],
                "p25": sorted_vals[n // 4] if n >= 4 else sorted_vals[0],
                "p75": sorted_vals[3 * n // 4] if n >= 4 else sorted_vals[-1]
            }
        
        return {
            "max_risk_score": calc_stats(max_risks),
            "critical_events": {
                "total": sum(critical_event_counts),
                "mean_per_twin": sum(critical_event_counts) / len(critical_event_counts) if critical_event_counts else 0,
                "twins_with_events": sum(1 for c in critical_event_counts if c > 0)
            },
            "convergence": {
                "twins_converged": len(convergence_times),
                "mean_convergence_hour": sum(convergence_times) / len(convergence_times) if convergence_times else None
            },
            "final_vitals": {
                key: calc_stats(values)
                for key, values in final_vitals.items()
            }
        }
    
    @staticmethod
    def create_virtual_trial_cohort(
        base_twin: TwinSimulationInput,
        parameter_variations: Dict[str, List[Any]],
        cohort_size: int = 100
    ) -> List[TwinSimulationInput]:
        """
        Generate a cohort by varying parameters of a base twin.
        
        Useful for virtual clinical trials and sensitivity analysis.
        
        Args:
            base_twin: Template twin configuration
            parameter_variations: Parameters to vary and their possible values
            cohort_size: Number of twins to generate
            
        Returns:
            List of twin inputs with varied parameters
        """
        import random
        
        twins = []
        
        for i in range(cohort_size):
            twin = copy.deepcopy(base_twin)
            twin.twin_id = f"{base_twin.twin_id}_var_{i:04d}"
            
            # Apply variations
            for param, values in parameter_variations.items():
                if param == "patient_age":
                    twin.patient_age = random.choice(values)
                elif param == "egfr":
                    twin.egfr = random.choice(values)
                elif param == "bp_systolic":
                    twin.baseline_vitals["bp_systolic"] = random.choice(values)
                elif param == "heart_rate":
                    twin.baseline_vitals["heart_rate"] = random.choice(values)
            
            twins.append(twin)
        
        return twins
