"""
Scenario Runner - What-If Scenario Simulation.

This module enables "what-if" analysis for clinical decision support:
- "What if I add this medication?"
- "What if the patient quits smoking?"
- "What if we increase exercise frequency?"
"""
from dataclasses import dataclass, field
from typing import Dict, Any, List, Optional, Literal
from datetime import datetime

from .twin_state import TwinState
from .simulation_engine import SimulationEngine
from .explanation_engine import ExplanationEngine


@dataclass
class Intervention:
    """
    A single intervention to apply in a simulation.
    
    Intervention types:
    - add_medication: Start a new medication
    - remove_medication: Discontinue a medication
    - add_supplement: Start a new supplement
    - remove_supplement: Stop a supplement
    - change_activity: Modify activity level
    - change_smoking: Modify smoking status
    - change_diet: Modify diet quality
    """
    type: Literal[
        "add_medication", 
        "remove_medication",
        "add_supplement",
        "remove_supplement",
        "change_activity",
        "change_smoking",
        "change_diet"
    ]
    target: str = ""  # Medication/supplement name or new value
    params: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for simulation engine."""
        result = {
            "type": self.type,
            "target": self.target
        }
        if self.params:
            result.update(self.params)
        return result
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Intervention":
        """Create Intervention from dictionary."""
        return cls(
            type=data.get("type", "add_medication"),
            target=data.get("target", ""),
            params={k: v for k, v in data.items() if k not in ("type", "target")}
        )


@dataclass
class Scenario:
    """
    A complete what-if scenario for simulation.
    
    Scenarios combine one or more interventions with a projection timeline
    to answer questions like "What happens in 6 months if we add metformin?"
    """
    name: str
    description: str
    interventions: List[Intervention]
    duration_days: int = 180  # Default 6 months projection
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "name": self.name,
            "description": self.description,
            "interventions": [i.to_dict() for i in self.interventions],
            "duration_days": self.duration_days
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Scenario":
        """Create Scenario from dictionary."""
        return cls(
            name=data.get("name", "Unnamed Scenario"),
            description=data.get("description", ""),
            interventions=[
                Intervention.from_dict(i) 
                for i in data.get("interventions", [])
            ],
            duration_days=data.get("duration_days", 180)
        )


@dataclass
class ScenarioResult:
    """
    Complete result of a scenario simulation.
    
    Contains:
    - Baseline state (before)
    - Projected state (after)
    - Detailed comparison
    - Natural language explanation
    """
    scenario: Scenario
    baseline_state: TwinState
    projected_state: TwinState
    comparison: Dict[str, Any]
    explanation: str
    executed_at: datetime = field(default_factory=datetime.utcnow)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to JSON-serializable dictionary."""
        return {
            "scenario": self.scenario.to_dict(),
            "baseline_state": self.baseline_state.to_dict(),
            "projected_state": self.projected_state.to_dict(),
            "comparison": self.comparison,
            "explanation": self.explanation,
            "executed_at": self.executed_at.isoformat()
        }


class ScenarioRunner:
    """
    Runs what-if scenarios against a patient's digital twin.
    
    This is the primary interface for clinical decision support,
    enabling visualization of treatment outcomes before implementation.
    """
    
    # Pre-built scenario templates for common use cases
    TEMPLATES = {
        "add_statin": Scenario(
            name="Start Statin Therapy",
            description="Evaluate adding a statin medication for cardiovascular risk reduction",
            interventions=[
                Intervention(type="add_medication", target="atorvastatin")
            ],
            duration_days=365
        ),
        "add_metformin": Scenario(
            name="Start Metformin",
            description="Evaluate adding metformin for diabetes prevention",
            interventions=[
                Intervention(type="add_medication", target="metformin")
            ],
            duration_days=180
        ),
        "quit_smoking": Scenario(
            name="Smoking Cessation",
            description="Project health improvements from quitting smoking",
            interventions=[
                Intervention(type="change_smoking", target="never")
            ],
            duration_days=365
        ),
        "increase_exercise": Scenario(
            name="Increase Physical Activity",
            description="Project health improvements from increased exercise",
            interventions=[
                Intervention(type="change_activity", target="active")
            ],
            duration_days=180
        ),
        "add_aspirin_warning": Scenario(
            name="Add Low-Dose Aspirin (Warning: Interactions)",
            description="Evaluate adding aspirin - checks for dangerous interactions",
            interventions=[
                Intervention(type="add_medication", target="aspirin")
            ],
            duration_days=90
        ),
        "comprehensive_prevention": Scenario(
            name="Comprehensive Prevention Plan",
            description="Statin + exercise + smoking cessation combined",
            interventions=[
                Intervention(type="add_medication", target="atorvastatin"),
                Intervention(type="change_activity", target="active"),
                Intervention(type="change_smoking", target="never")
            ],
            duration_days=365
        )
    }
    
    def __init__(self):
        """Initialize the scenario runner."""
        self.simulation_engine = SimulationEngine()
        self.explanation_engine = ExplanationEngine()
    
    async def run_scenario(
        self,
        baseline_state: TwinState,
        scenario: Scenario
    ) -> ScenarioResult:
        """
        Run a complete what-if scenario simulation.
        
        Args:
            baseline_state: Current patient TwinState
            scenario: Scenario to simulate
            
        Returns:
            Complete ScenarioResult with before/after comparison
        """
        # Convert interventions to dict format for simulation engine
        intervention_dicts = [i.to_dict() for i in scenario.interventions]
        
        # Run simulation
        projected_state = await self.simulation_engine.step_forward(
            state=baseline_state,
            delta_days=scenario.duration_days,
            interventions=intervention_dicts
        )
        
        # Generate comparison
        comparison = await self.simulation_engine.compare_states(
            state_before=baseline_state,
            state_after=projected_state
        )
        
        # Generate explanation
        explanation = self.explanation_engine.explain_scenario_comparison(
            comparison=comparison,
            scenario_name=scenario.name
        )
        
        return ScenarioResult(
            scenario=scenario,
            baseline_state=baseline_state,
            projected_state=projected_state,
            comparison=comparison,
            explanation=explanation
        )
    
    async def run_template(
        self,
        baseline_state: TwinState,
        template_name: str
    ) -> ScenarioResult:
        """
        Run a pre-built scenario template.
        
        Args:
            baseline_state: Current patient TwinState
            template_name: Key from TEMPLATES dict
            
        Returns:
            ScenarioResult or raises KeyError for unknown template
        """
        if template_name not in self.TEMPLATES:
            available = ", ".join(self.TEMPLATES.keys())
            raise KeyError(f"Unknown template '{template_name}'. Available: {available}")
        
        scenario = self.TEMPLATES[template_name]
        return await self.run_scenario(baseline_state, scenario)
    
    async def compare_scenarios(
        self,
        baseline_state: TwinState,
        scenarios: List[Scenario]
    ) -> Dict[str, Any]:
        """
        Compare multiple scenarios against the same baseline.
        
        Useful for treatment decision support: "Which approach is better?"
        
        Args:
            baseline_state: Current patient TwinState
            scenarios: List of scenarios to compare
            
        Returns:
            Comparison report with all scenarios ranked by outcome
        """
        results = []
        
        for scenario in scenarios:
            result = await self.run_scenario(baseline_state, scenario)
            
            # Extract key metrics for comparison
            score_delta = 0
            if result.comparison.get("health_score_delta"):
                score_delta = result.comparison["health_score_delta"]["delta"]
            
            # Count new interactions (negative)
            new_interactions = 0
            if result.comparison.get("interaction_changes"):
                new_interactions = len(result.comparison["interaction_changes"].get("new", []))
            
            results.append({
                "scenario_name": scenario.name,
                "health_score_delta": score_delta,
                "new_interactions": new_interactions,
                "result": result
            })
        
        # Rank by health score improvement (minus penalty for new interactions)
        results.sort(key=lambda r: r["health_score_delta"] - (r["new_interactions"] * 5), reverse=True)
        
        return {
            "baseline_score": baseline_state.risk_profile.overall_score if baseline_state.risk_profile else None,
            "scenarios_ranked": [
                {
                    "rank": i + 1,
                    "name": r["scenario_name"],
                    "score_improvement": r["health_score_delta"],
                    "interaction_warnings": r["new_interactions"],
                    "recommendation": "Recommended" if i == 0 else "Alternative"
                }
                for i, r in enumerate(results)
            ],
            "full_results": [r["result"].to_dict() for r in results]
        }
    
    def get_available_templates(self) -> List[Dict[str, str]]:
        """Get list of available scenario templates."""
        return [
            {
                "key": key,
                "name": scenario.name,
                "description": scenario.description
            }
            for key, scenario in self.TEMPLATES.items()
        ]
