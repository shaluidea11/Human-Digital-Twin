"""
Tests for Visual State Adapter.

Verifies mapping from OrganStressProfile to VisualState.
"""
import sys
import os

# Add parent directory to path for human_digital_twin module
project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, project_root)

from datetime import datetime


def test_organ_status_mapping():
    """Test that OrganStatus maps correctly to visual properties."""
    from human_digital_twin.digital_twin_state.components import OrganScore, OrganStatus
    from human_digital_twin.visual_state_adapter.adapter import VisualStateAdapter
    
    # Test HEALTHY
    healthy_organ = OrganScore(
        organ="liver",
        score=0.1,
        status=OrganStatus.HEALTHY,
        confidence=0.9
    )
    visual = VisualStateAdapter._map_organ_score(healthy_organ)
    assert visual.status == "stable"
    assert visual.color_hint == "green"
    assert 0.0 <= visual.intensity <= 0.2
    print("✓ HEALTHY organ maps correctly")
    
    # Test MODERATE_STRESS
    stressed_organ = OrganScore(
        organ="kidney",
        score=0.5,
        status=OrganStatus.MODERATE_STRESS,
        confidence=0.8
    )
    visual = VisualStateAdapter._map_organ_score(stressed_organ)
    assert visual.status == "stressed"
    assert visual.color_hint == "orange"
    assert 0.4 <= visual.intensity <= 0.6
    print("✓ MODERATE_STRESS organ maps correctly")
    
    # Test SEVERE_STRESS
    critical_organ = OrganScore(
        organ="heart",
        score=0.9,
        status=OrganStatus.SEVERE_STRESS,
        confidence=0.85
    )
    visual = VisualStateAdapter._map_organ_score(critical_organ)
    assert visual.status == "critical"
    assert visual.color_hint == "red"
    assert 0.8 <= visual.intensity <= 1.0
    print("✓ SEVERE_STRESS organ maps correctly")


def test_heart_pulse_rate():
    """Test that heart organ gets pulse_rate from heart_rate."""
    from human_digital_twin.digital_twin_state.components import OrganScore, OrganStatus
    from human_digital_twin.visual_state_adapter.adapter import VisualStateAdapter
    
    heart_organ = OrganScore(
        organ="heart",
        score=0.1,
        status=OrganStatus.HEALTHY,
        confidence=0.9
    )
    
    # With heart rate
    visual = VisualStateAdapter._map_organ_score(heart_organ, heart_rate_bpm=60)
    assert visual.pulse_rate == 1.0  # 60 bpm = 1 beat/sec
    print("✓ Heart pulse_rate calculated correctly")
    
    # With 72 bpm
    visual = VisualStateAdapter._map_organ_score(heart_organ, heart_rate_bpm=72)
    assert visual.pulse_rate == 1.2  # 72 bpm = 1.2 beats/sec
    print("✓ Heart pulse_rate 72bpm = 1.2/sec")
    
    # Without heart rate
    visual = VisualStateAdapter._map_organ_score(heart_organ, heart_rate_bpm=None)
    assert visual.pulse_rate is None
    print("✓ Heart pulse_rate None when no heart rate")


def test_full_state_transformation():
    """Test transforming a complete UnifiedDigitalTwinState."""
    from human_digital_twin.digital_twin_state.unified_state import UnifiedDigitalTwinState
    from human_digital_twin.digital_twin_state.components import (
        OrganStressProfile, OrganScore, OrganStatus, VitalsState
    )
    from human_digital_twin.visual_state_adapter.adapter import VisualStateAdapter
    
    organ_stress = OrganStressProfile(
        liver=OrganScore(organ="liver", score=0.5, status=OrganStatus.MODERATE_STRESS),
        kidney=OrganScore(organ="kidney", score=0.2, status=OrganStatus.MILD_STRESS),
        heart=OrganScore(organ="heart", score=0.1, status=OrganStatus.HEALTHY),
        pancreas=OrganScore(organ="pancreas", score=0.0, status=OrganStatus.HEALTHY),
        lungs=OrganScore.healthy("lungs"),
        brain=OrganScore.healthy("brain"),
    )
    
    vitals = VitalsState(heart_rate=72)
    
    state = UnifiedDigitalTwinState.create_initial(
        patient_id="test-patient-123",
        first_name="Test",
        last_name="Patient",
        organ_stress=organ_stress,
        vitals=vitals,
    )
    
    visual_response = VisualStateAdapter.from_twin_state(state)
    
    assert visual_response.patient_id == "test-patient-123"
    assert len(visual_response.organs) == 6
    assert visual_response.heart_rate_bpm == 72
    
    # Check liver is stressed
    liver = next(o for o in visual_response.organs if o.organ_id == "liver")
    assert liver.status == "stressed"
    assert liver.color_hint == "orange"
    
    # Check heart has pulse_rate
    heart = next(o for o in visual_response.organs if o.organ_id == "heart")
    assert heart.pulse_rate == 1.2  # 72 bpm / 60
    
    print("✓ Full state transformation works correctly")
    print(f"  Organs: {[o.organ_id for o in visual_response.organs]}")


def test_explanation_reference_ids():
    """Test that each organ gets a unique explanation reference ID."""
    from human_digital_twin.digital_twin_state.components import OrganScore, OrganStatus
    from human_digital_twin.visual_state_adapter.adapter import VisualStateAdapter
    
    organ = OrganScore(
        organ="liver",
        score=0.5,
        status=OrganStatus.MODERATE_STRESS,
    )
    
    visual1 = VisualStateAdapter._map_organ_score(organ)
    visual2 = VisualStateAdapter._map_organ_score(organ)
    
    assert visual1.explanation_reference_id.startswith("exp-liver-")
    assert visual2.explanation_reference_id.startswith("exp-liver-")
    assert visual1.explanation_reference_id != visual2.explanation_reference_id
    print("✓ Explanation reference IDs are unique and formatted correctly")


def run_all_tests():
    """Run all tests."""
    print("=" * 60)
    print("Running Visual State Adapter Tests")
    print("=" * 60)
    
    try:
        test_organ_status_mapping()
        test_heart_pulse_rate()
        test_full_state_transformation()
        test_explanation_reference_ids()
        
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
