from hypothesis import HealthCheck, given, settings, strategies as st

from backend import clock, db, ledger

payloads = st.lists(st.dictionaries(st.text(max_size=5), st.integers() | st.text(max_size=8), max_size=4),
                    min_size=1, max_size=12)
HS = settings(max_examples=25, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture])


def _fill(items):
    db.init_schema(fresh=True)
    clock.reset()
    for p in items:
        ledger.append("test", p, "s1")


@HS
@given(payloads)
def test_chain_verifies_after_appends(items):
    _fill(items)
    r = ledger.verify_chain()
    assert r["ok"] and r["broken_seq"] is None and r["length"] == len(items)


@HS
@given(payloads, st.data())
def test_tampered_payload_returns_its_seq(items, data):
    _fill(items)
    seq = data.draw(st.integers(1, len(items)))
    db.execute("UPDATE ledger SET payload_json=? WHERE seq=?", ('{"evil":1}', seq))
    r = ledger.verify_chain()
    assert not r["ok"] and r["broken_seq"] == seq


def test_forged_rehashed_chain_fails_anchor():
    _fill([{"a": i} for i in range(5)])
    anchor = ledger.head()
    blocks = ledger.blocks()
    blocks[1]["payload"] = {"a": 999}
    prev = blocks[1]["prev_hash"]
    for b in blocks[1:]:
        b["prev_hash"] = prev
        b["hash"] = prev = ledger.block_hash(prev, b["seq"], b["ts"], b["event_type"], b["payload"])
    r = ledger.verify_blocks(blocks, anchor)
    assert r["broken_seq"] is None and r["anchor_ok"] is False and not r["ok"]


def test_genesis_and_canonical():
    _fill([{"b": 1, "a": 2}])
    b = ledger.blocks()[0]
    assert b["prev_hash"] == "0" * 64
    assert ledger.canonical({"b": 1, "a": 2}) == '{"a":2,"b":1}'
