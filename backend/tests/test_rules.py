import pytest

from backend import blackboard
from backend.rules import engine


@pytest.fixture
def l1():
    s = blackboard.create_session("auth", "replay")
    l0 = blackboard.add_entry(s["id"], 0, "fact", "REQ", {"text": "t"}, "Spec", status="accepted")
    return blackboard.add_entry(s["id"], 1, "hypothesis", "D", {"component": "auth"}, "Architect", target_id=l0["id"])


def l2(l1, **content):
    base = {"component": "auth", "approach": "x"}
    return blackboard.add_entry(l1["session_id"], 2, "hypothesis", "P", {**base, **content}, "Developer",
                                target_id=l1["id"])


def verdict(rule_id, entry):
    return engine.CHECKS[rule_id](entry)[0]


def test_rules_table_parsed():
    rules = engine.load_rules()
    assert set(rules) == {"SEC-001", "SEC-002", "SEC-003", "ARC-001", "ARC-002", "REQ-001", "CON-001", "TST-001"}
    assert set(rules) - {"REQ-001"} == set(engine.CHECKS)
    assert rules["SEC-001"].severity == "high"


def test_sec_001(l1):
    assert verdict("SEC-001", l2(l1, password_storage="plaintext")) == "FAIL"
    assert verdict("SEC-001", l2(l1, password_storage="argon2")) == "PASS"
    assert verdict("SEC-001", l2(l1)) == "UNKNOWN"
    assert verdict("SEC-001", l2(l1, component="upload")) == "NA"


def test_sec_002(l1):
    assert verdict("SEC-002", l2(l1, secrets_in_code=True)) == "FAIL"
    assert verdict("SEC-002", l2(l1, secrets_in_code=False, approach='api_key = "abcd1234"')) == "FAIL"
    assert verdict("SEC-002", l2(l1, secrets_in_code=False)) == "PASS"
    assert verdict("SEC-002", l2(l1)) == "UNKNOWN"


def test_sec_003(l1):
    assert verdict("SEC-003", l2(l1, rate_limited=False)) == "FAIL"
    assert verdict("SEC-003", l2(l1, rate_limited=True)) == "PASS"
    assert verdict("SEC-003", l2(l1)) == "UNKNOWN"
    assert verdict("SEC-003", l2(l1, component="storage")) == "NA"


def test_arc_001(l1):
    assert verdict("ARC-001", l2(l1)) == "PASS"
    orphan = blackboard.add_entry(l1["session_id"], 2, "hypothesis", "P", {}, "Developer", target_id="nope")
    assert verdict("ARC-001", orphan) == "UNKNOWN"
    blackboard.update_entry(l1["id"], status="rejected")
    assert verdict("ARC-001", l2(l1)) == "FAIL"


def test_arc_002(l1):
    assert verdict("ARC-002", l2(l1, libraries=["pymongo"], database="mongodb")) == "FAIL"
    ok = l2(l1, libraries=["psycopg2-binary", "argon2", "hashlib"], database="postgresql")
    assert verdict("ARC-002", ok) == "PASS"
    assert verdict("ARC-002", l2(l1, libraries=["bcrypt"])) == "UNKNOWN"


def test_con_001(l1):
    a, b = l2(l1), l2(l1)
    assert verdict("CON-001", blackboard.get_entry(a["id"])) == "PASS"
    blackboard.update_entry(a["id"], contradicts=[b["id"]])
    assert verdict("CON-001", blackboard.get_entry(a["id"])) == "FAIL"


def test_tst_001(l1):
    assert verdict("TST-001", l2(l1)) == "FAIL"
    assert verdict("TST-001", l2(l1, test_criteria=["hash verified on login"])) == "PASS"


def test_decision_rule(l1):
    assert engine.should_reject(engine.evaluate(l2(l1, password_storage="plaintext")))
    good = l2(l1, password_storage="argon2", secrets_in_code=False, rate_limited=True,
              libraries=["bcrypt"], database="postgresql", test_criteria=["t"])
    assert not engine.should_reject(engine.evaluate(good))


def test_req_001(l1):
    assert [c["verdict"] for c in engine.requirement_coverage(l1["session_id"])] == ["FAIL"]
    blackboard.update_entry(l2(l1)["id"], status="accepted")
    assert [c["verdict"] for c in engine.requirement_coverage(l1["session_id"])] == ["PASS"]
