"""Unit tests for requirement state management in Blackboard."""
import pytest

from backend import blackboard


def test_requirement_state_initialization():
    """Test that requirements start with default Pending state."""
    sess = blackboard.create_session("test", "replay")
    req = blackboard.add_entry(
        sess["id"], 0, "fact", "Test requirement",
        {"text": "WHEN x THE system SHALL y"}, "TestKS"
    )
    
    state = blackboard.get_requirement_state(req["id"])
    assert state["state"] == "Pending"
    assert state["recovery_attempt"] == 0
    assert state["recovery_timestamp"] is None


def test_valid_transition_pending_to_in_progress():
    """Test valid transition: Pending ? In Progress."""
    sess = blackboard.create_session("test", "replay")
    req = blackboard.add_entry(
        sess["id"], 0, "fact", "Test requirement",
        {"text": "WHEN x THE system SHALL y", "state": "Pending", "recovery_attempt": 0},
        "TestKS"
    )
    
    updated = blackboard.update_requirement_state(req["id"], "In Progress")
    assert updated["content"]["state"] == "In Progress"
    assert updated["content"]["recovery_attempt"] == 0


def test_valid_transition_in_progress_to_recovering_with_increment():
    """Test first recovery: In Progress ? Recovering with increment."""
    sess = blackboard.create_session("test", "replay")
    req = blackboard.add_entry(
        sess["id"], 0, "fact", "Test requirement",
        {"text": "WHEN x THE system SHALL y", "state": "In Progress", "recovery_attempt": 0},
        "TestKS"
    )
    
    updated = blackboard.update_requirement_state(
        req["id"], "Recovering", increment_recovery=True
    )
    assert updated["content"]["state"] == "Recovering"
    assert updated["content"]["recovery_attempt"] == 1
    assert updated["content"]["recovery_timestamp"] is not None


def test_valid_transition_in_progress_to_covered():
    """Test successful resolution: In Progress ? Covered."""
    sess = blackboard.create_session("test", "replay")
    req = blackboard.add_entry(
        sess["id"], 0, "fact", "Test requirement",
        {"text": "WHEN x THE system SHALL y", "state": "In Progress", "recovery_attempt": 0},
        "TestKS"
    )
    
    updated = blackboard.update_requirement_state(req["id"], "Covered")
    assert updated["content"]["state"] == "Covered"


def test_valid_transition_recovering_to_in_progress():
    """Test alternative design created: Recovering ? In Progress."""
    sess = blackboard.create_session("test", "replay")
    req = blackboard.add_entry(
        sess["id"], 0, "fact", "Test requirement",
        {"text": "WHEN x THE system SHALL y", "state": "Recovering", "recovery_attempt": 1},
        "TestKS"
    )
    
    updated = blackboard.update_requirement_state(req["id"], "In Progress")
    assert updated["content"]["state"] == "In Progress"
    assert updated["content"]["recovery_attempt"] == 1  # Should not change


def test_valid_transition_recovering_to_covered():
    """Test alternative succeeded: Recovering ? Covered."""
    sess = blackboard.create_session("test", "replay")
    req = blackboard.add_entry(
        sess["id"], 0, "fact", "Test requirement",
        {"text": "WHEN x THE system SHALL y", "state": "Recovering", "recovery_attempt": 1},
        "TestKS"
    )
    
    updated = blackboard.update_requirement_state(req["id"], "Covered")
    assert updated["content"]["state"] == "Covered"


def test_valid_transition_in_progress_to_unresolved():
    """Test second recovery failure: In Progress -> Unresolved (recovery_attempt = 2)."""
    sess = blackboard.create_session("test", "replay")
    req = blackboard.add_entry(
        sess["id"], 0, "fact", "Test requirement",
        {"text": "WHEN x THE system SHALL y", "state": "In Progress", "recovery_attempt": 2},
        "TestKS"
    )
    
    updated = blackboard.update_requirement_state(req["id"], "Unresolved")
    assert updated["content"]["state"] == "Unresolved"


def test_invalid_transition_pending_to_covered():
    """Test invalid transition raises ValueError."""
    sess = blackboard.create_session("test", "replay")
    req = blackboard.add_entry(
        sess["id"], 0, "fact", "Test requirement",
        {"text": "WHEN x THE system SHALL y", "state": "Pending", "recovery_attempt": 0},
        "TestKS"
    )
    
    with pytest.raises(ValueError, match="invalid transition"):
        blackboard.update_requirement_state(req["id"], "Covered")


def test_invalid_transition_covered_to_recovering():
    """Test terminal state Covered blocks transitions."""
    sess = blackboard.create_session("test", "replay")
    req = blackboard.add_entry(
        sess["id"], 0, "fact", "Test requirement",
        {"text": "WHEN x THE system SHALL y", "state": "Covered", "recovery_attempt": 0},
        "TestKS"
    )
    
    with pytest.raises(ValueError, match="invalid transition"):
        blackboard.update_requirement_state(req["id"], "Recovering")


def test_invalid_transition_unresolved_to_recovering():
    """Test terminal state Unresolved blocks transitions."""
    sess = blackboard.create_session("test", "replay")
    req = blackboard.add_entry(
        sess["id"], 0, "fact", "Test requirement",
        {"text": "WHEN x THE system SHALL y", "state": "Unresolved", "recovery_attempt": 2},
        "TestKS"
    )
    
    with pytest.raises(ValueError, match="invalid transition"):
        blackboard.update_requirement_state(req["id"], "Recovering")


def test_increment_recovery_only_valid_for_recovering():
    """Test increment_recovery raises error for non-Recovering transitions."""
    sess = blackboard.create_session("test", "replay")
    req = blackboard.add_entry(
        sess["id"], 0, "fact", "Test requirement",
        {"text": "WHEN x THE system SHALL y", "state": "In Progress", "recovery_attempt": 0},
        "TestKS"
    )
    
    with pytest.raises(ValueError, match="increment_recovery only valid for Recovering"):
        blackboard.update_requirement_state(req["id"], "Covered", increment_recovery=True)


def test_recovery_attempt_cannot_exceed_two():
    """Test recovery_attempt cannot be incremented beyond 2."""
    sess = blackboard.create_session("test", "replay")
    req = blackboard.add_entry(
        sess["id"], 0, "fact", "Test requirement",
        {"text": "WHEN x THE system SHALL y", "state": "In Progress", "recovery_attempt": 2},
        "TestKS"
    )
    
    with pytest.raises(ValueError, match="recovery_attempt already at max"):
        blackboard.update_requirement_state(
            req["id"], "Recovering", increment_recovery=True
        )


def test_recovery_attempt_increments_exactly_once():
    """Test recovery_attempt increments by exactly 1 per Recovering transition."""
    sess = blackboard.create_session("test", "replay")
    req = blackboard.add_entry(
        sess["id"], 0, "fact", "Test requirement",
        {"text": "WHEN x THE system SHALL y", "state": "In Progress", "recovery_attempt": 0},
        "TestKS"
    )
    
    # First recovery
    updated = blackboard.update_requirement_state(
        req["id"], "Recovering", increment_recovery=True
    )
    assert updated["content"]["recovery_attempt"] == 1
    
    # Transition back to In Progress (new alternative design created)
    updated = blackboard.update_requirement_state(updated["id"], "In Progress")
    assert updated["content"]["recovery_attempt"] == 1  # Should not change
    
    # Second recovery attempt would not use increment_recovery
    # Instead, caller checks recovery_attempt >= 1 and transitions to Unresolved


def test_get_requirement_state_backward_compatibility():
    """Test get_requirement_state handles legacy requirements without state fields."""
    sess = blackboard.create_session("test", "replay")
    req = blackboard.add_entry(
        sess["id"], 0, "fact", "Legacy requirement",
        {"text": "WHEN x THE system SHALL y"},  # No state fields
        "TestKS"
    )
    
    state = blackboard.get_requirement_state(req["id"])
    assert state["state"] == "Pending"  # Default
    assert state["recovery_attempt"] == 0  # Default
    assert state["recovery_timestamp"] is None


def test_update_non_requirement_raises_error():
    """Test update_requirement_state raises error for non-L0 entries."""
    sess = blackboard.create_session("test", "replay")
    l1 = blackboard.add_entry(
        sess["id"], 1, "hypothesis", "Design",
        {"component": "api", "api": "POST /x", "data_model": "id"},
        "Architect"
    )
    
    with pytest.raises(ValueError, match="not an L0 requirement"):
        blackboard.update_requirement_state(l1["id"], "In Progress")
