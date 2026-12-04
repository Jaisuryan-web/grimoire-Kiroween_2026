"""Unit tests for technology constraint parsing in KS base module."""
from backend.ks import base


def test_technology_constraints_parsing():
    """Test parsing tech.md returns correct libraries and databases."""
    tc = base.technology_constraints()
    
    # Verify expected libraries from tech.md
    assert "fastapi" in tc["libraries"]
    assert "flask" in tc["libraries"]
    assert "psycopg" in tc["libraries"]
    assert "argon2-cffi" in tc["libraries"]
    assert "bcrypt" in tc["libraries"]
    assert "slowapi" in tc["libraries"]
    assert "pillow" in tc["libraries"]
    assert "clamd" in tc["libraries"]
    
    # Verify expected databases
    assert "postgresql" in tc["databases"]
    
    # Verify raw_text is populated
    assert "postgresql" in tc["raw_text"]
    assert "fastapi" in tc["raw_text"] or "Approved libraries" in tc["raw_text"]


def test_constraints_prompt_formatting():
    """Test constraints_prompt() formats correctly for system prompt injection."""
    prompt = base.constraints_prompt()
    
    # Verify structure
    assert "Technology Constraints" in prompt
    assert "ARC-002" in prompt
    assert "Approved libraries:" in prompt
    assert "Approved databases:" in prompt
    assert "postgresql" in prompt
    
    # Verify warning about rejection
    assert "rejected" in prompt.lower() or "ONLY" in prompt


def test_technology_constraints_caching():
    """Test that technology_constraints is cached for performance."""
    # Call twice - should return same object due to @lru_cache
    tc1 = base.technology_constraints()
    tc2 = base.technology_constraints()
    
    # Should be exact same dict object (cached)
    assert tc1 is tc2
