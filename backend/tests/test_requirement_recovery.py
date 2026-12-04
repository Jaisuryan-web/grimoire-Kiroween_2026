import json
import sqlite3
from concurrent.futures import ThreadPoolExecutor
import pytest
from backend import blackboard, db, ledger, llm, scheduler
from backend.tests.conftest import fake_reply


def requirement(mode='local'):
    s = blackboard.create_session('test', mode)
    r = blackboard.add_entry(s['id'], 0, 'fact', 'Auth', {'text': 'Hash password'}, 'Spec')
    return s, r


@pytest.mark.parametrize('success', [True, False])
def test_actual_recovery(monkeypatch, success):
    s, r = requirement()
    designs = 0
    def call(mode, messages):
        nonlocal designs
        system = messages[0]['content']
        user = json.loads(messages[1]['content'])
        reply = json.loads(fake_reply(messages))
        if system.startswith('You are the Architect'):
            designs += 1
            reply['hypotheses'][0]['data_model'] = f'credentials schema {designs}'
        elif system.startswith('You are the Developer') and (not success or designs == 1):
            reply['hypotheses'][0]['database'] = 'mongodb'
        return json.dumps(reply), 10, 'mock'
    monkeypatch.setattr(llm, '_call', call)
    m = scheduler.run_session(s['id'], 60, fixtures=False, delay=0)
    state = blackboard.get_requirement_state(r['id'])
    assert state['state'] == ('Covered' if success else 'Unresolved')
    assert state['recovery_attempt'] == (1 if success else 2)
    assert designs == (2 if success else 3)
    assert m['requirements_covered'] == int(success)
    assert ledger.verify_chain()['ok']


def test_rollback():
    _, r = requirement()
    blackboard.update_requirement_state(r['id'], 'In Progress')
    before = blackboard.get_entry(r['id']); head = ledger.head()
    db.get().execute("CREATE TRIGGER fail_state BEFORE INSERT ON ledger WHEN NEW.event_type='requirement.state_changed' BEGIN SELECT RAISE(ABORT,'test failure'); END")
    with pytest.raises(sqlite3.IntegrityError):
        blackboard.update_requirement_state(r['id'], 'Recovering', True)
    assert blackboard.get_entry(r['id']) == before
    assert ledger.head() == head


def test_concurrent_increment():
    _, r = requirement()
    blackboard.update_requirement_state(r['id'], 'In Progress')
    def attempt(_):
        try:
            blackboard.update_requirement_state(r['id'], 'Recovering', True)
            return True
        except ValueError:
            return False
    with ThreadPoolExecutor(max_workers=5) as pool:
        assert sum(pool.map(attempt, range(5))) == 1
    assert blackboard.get_requirement_state(r['id'])['recovery_attempt'] == 1


def test_unresolved_requires_two():
    _, r = requirement()
    blackboard.update_requirement_state(r['id'], 'In Progress')
    with pytest.raises(ValueError):
        blackboard.update_requirement_state(r['id'], 'Unresolved')
    blackboard.update_requirement_state(r['id'], 'Recovering', True)
    with pytest.raises(ValueError):
        blackboard.update_requirement_state(r['id'], 'Unresolved')
