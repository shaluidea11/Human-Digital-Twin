"""
Tests for Causal Explanation Tree System.

Verifies ExplanationBuilder, renderers, and integration.
"""
import sys
import os

# Add parent directory to path for human_digital_twin module
project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, project_root)

import json
from datetime import datetime
from datetime import datetime
import json
from datetime import datetime

# Test ExplanationBuilder
def test_explanation_builder_basic():
    """Test basic builder functionality."""
    from human_digital_twin.explanations.builder import ExplanationBuilder, DataPoint
    
    builder = ExplanationBuilder.for_warning("test-warning-123")
    
    explanation = (
        builder
        .with_trigger("Drug Added", "Metformin was added to treatment regimen")
        .with_mechanism("Hypoglycemia Risk", "Combined effect increases hypoglycemia risk", confidence=0.85)
        .add_evidence("Current Medications", "Patient is on 3 medications", [
            DataPoint(name="med1", value="Metformin"),
            DataPoint(name="med2", value="Glipizide"),
        ])
        .add_affected_model("SafetyValidator", "1.0.0", contribution=0.9)
        .with_uncertainty(0.10, 0.25, 0.95)
        .build()
    )
    
    assert explanation is not None
    assert explanation.target_type == "warning"
    assert explanation.target_id == "test-warning-123"
    assert explanation.trigger.title == "Drug Added"
    assert explanation.mechanism.title == "Hypoglycemia Risk"
    assert explanation.mechanism.confidence == 0.85
    assert len(explanation.evidence) == 1
    assert len(explanation.affected_models) == 1
    assert explanation.uncertainty is not None
    assert explanation.uncertainty.lower_bound == 0.10
    assert explanation.uncertainty.upper_bound == 0.25
    print("✓ test_explanation_builder_basic passed")


def test_explanation_builder_factory_methods():
    """Test factory methods for different explanation types."""
    from human_digital_twin.explanations.builder import ExplanationBuilder
    
    # Test different factory methods
    warning_builder = ExplanationBuilder.for_warning("warn-1")
    assert warning_builder._target_type == "warning"
    
    risk_builder = ExplanationBuilder.for_risk("risk-1")
    assert risk_builder._target_type == "risk"
    
    suggestion_builder = ExplanationBuilder.for_suggestion("suggest-1")
    assert suggestion_builder._target_type == "suggestion"
    
    safety_builder = ExplanationBuilder.for_safety_validation("safety-1")
    assert safety_builder._target_type == "safety_validation"
    
    interaction_builder = ExplanationBuilder.for_interaction("interaction-1")
    assert interaction_builder._target_type == "interaction"
    
    print("✓ test_explanation_builder_factory_methods passed")


def test_human_readable_renderer():
    """Test human-readable markdown rendering."""
    from human_digital_twin.explanations.builder import ExplanationBuilder, DataPoint
    from human_digital_twin.explanations.renderer import HumanReadableRenderer
    
    explanation = (
        ExplanationBuilder.for_risk("risk-test")
        .with_trigger("Risk Assessment", "Diabetes risk assessment performed")
        .with_mechanism("Elevated Risk", "Multiple risk factors identified", confidence=0.8)
        .add_evidence("Lab Values", "Recent lab results", [
            DataPoint(name="HbA1c", value=7.2, unit="%"),
            DataPoint(name="Glucose", value=145, unit="mg/dL"),
        ])
        .add_affected_model("DiabetesRiskModel", "1.2.0", contribution=1.0)
        .build()
    )
    
    renderer = HumanReadableRenderer()
    markdown_output = renderer.render(explanation)
    
    assert "# 📊 Explanation: Risk" in markdown_output
    assert "## 🔥 Trigger: What Changed" in markdown_output
    assert "## ⚙️ Mechanism: Why It Matters" in markdown_output
    assert "Elevated Risk" in markdown_output
    assert "HbA1c" in markdown_output
    print("✓ test_human_readable_renderer passed")
    print("\n--- Sample Markdown Output ---")
    print(markdown_output[:500] + "...")


def test_machine_readable_renderer():
    """Test machine-readable JSON-LD rendering."""
    from human_digital_twin.explanations.builder import ExplanationBuilder
    from human_digital_twin.explanations.renderer import MachineReadableRenderer
    
    explanation = (
        ExplanationBuilder.for_safety_validation("safety-test")
        .with_trigger("Drug Added", "New medication added")
        .with_mechanism("Interaction Check", "Checking for interactions", confidence=0.9)
        .add_affected_model("InteractionDetector", "2.1.0", contribution=1.0)
        .build()
    )
    
    renderer = MachineReadableRenderer(include_context=True, include_hash=True)
    json_output = renderer.render(explanation)
    
    assert "@context" in json_output
    assert "@type" in json_output
    assert json_output["@type"] == "hdtp:CausalExplanationTree"
    assert "trigger" in json_output
    assert "mechanism" in json_output
    assert "integrity_hash" in json_output
    assert "provenance" in json_output
    
    # Verify integrity
    assert renderer.verify_integrity(json_output) == True
    
    print("✓ test_machine_readable_renderer passed")
    print("\n--- Sample JSON-LD Output ---")
    print(json.dumps(json_output, indent=2, default=str)[:600] + "...")


def test_confidence_calculation():
    """Test aggregate confidence calculation."""
    from human_digital_twin.explanations.builder import ExplanationBuilder
    
    explanation = (
        ExplanationBuilder.for_warning("test")
        .with_trigger("Test", "Test trigger", confidence=0.9)
        .with_mechanism("Test", "Test mechanism", confidence=0.8)
        .add_evidence("Evidence", "Test evidence", confidence=0.85)
        .add_affected_model("Model", "1.0", contribution=0.7)
        .build()
    )
    
    # Confidence should be calculated from components
    assert 0.7 < explanation.overall_confidence < 0.9
    print(f"✓ test_confidence_calculation passed (confidence: {explanation.overall_confidence:.2f})")


def test_quick_factory_functions():
    """Test quick factory functions for common cases."""
    from human_digital_twin.explanations.builder import (
        explain_drug_interaction,
        explain_risk_prediction,
        explain_safety_warning
    )
    
    # Drug interaction explanation
    interaction = explain_drug_interaction(
        interaction_id="int-123",
        drug1="Warfarin",
        drug2="Aspirin",
        description="Both drugs increase bleeding risk",
        severity="major",
        confidence=0.9
    )
    assert interaction.target_type == "interaction"
    assert "Warfarin-Aspirin" in interaction.mechanism.title
    print("✓ explain_drug_interaction works")
    
    # Risk prediction explanation
    risk = explain_risk_prediction(
        risk_id="risk-456",
        risk_type="diabetes",
        probability=0.45,
        factors=["BMI > 30", "Family history", "Sedentary lifestyle"],
        model_name="DiabetesRiskModel",
        model_version="1.2.0"
    )
    assert risk.target_type == "risk"
    assert len(risk.evidence) > 0
    print("✓ explain_risk_prediction works")
    
    # Safety warning explanation
    safety = explain_safety_warning(
        warning_id="warn-789",
        severity="critical",
        reason="High-risk drug category",
        recommendation="Consult physician before use",
        related_items=["Warfarin", "NSAIDs"]
    )
    assert safety.target_type == "warning"
    print("✓ explain_safety_warning works")


def run_all_tests():
    """Run all tests."""
    print("=" * 60)
    print("Running Causal Explanation Tree Tests")
    print("=" * 60)
    
    try:
        test_explanation_builder_basic()
        test_explanation_builder_factory_methods()
        test_human_readable_renderer()
        test_machine_readable_renderer()
        test_confidence_calculation()
        test_quick_factory_functions()
        
        print("\n" + "=" * 60)
        print("✅ ALL TESTS PASSED")
        print("=" * 60)
        return True
    except Exception as e:
        print(f"\n❌ TEST FAILED: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    run_all_tests()
