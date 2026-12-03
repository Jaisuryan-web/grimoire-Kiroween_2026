"""Service functions shared by the REST API, CLI and MCP tools (no duplicated logic)."""
import copy
import json

from backend import blackboard, ledger, llm, scheduler, spec_import
from backend.config import ROOT

ANCHORS = ROOT / "demo" / "anchors.json"
BENCHMARK = ROOT / "demo" / "benchmark.json"


def create_session(spec: str, mode: str = "replay", path: str | None = None, pipeline: str = "grimoire") -> dict:
    p = spec_import.safe_path(path) if path else spec_import.demo_spec(spec)
    provider, model = llm.provider_for(scheduler.LLM_MODES.get(mode, "replay"))
    return spec_import.import_spec(p, spec, mode, pipeline, provider, model)


def run(session_id: str, max_ksis: int | None = None) -> dict:
    return scheduler.run_session(session_id, max_ksis)


def verified_plan(session_id: str) -> str:
    """Accepted L2 proposals as a tasks.md checklist with rule evidence, ending with the ledger anchor."""
    if not blackboard.get_session(session_id):
        raise KeyError(session_id)
    lines = [f"## GRIMOIRE verified plan ({session_id})", ""]
    for d in blackboard.get_entries(session_id, level=3, kind="decision", status="accepted"):
        if d["content"].get("decision") != "accepted":
            continue
        l2 = blackboard.get_entry(d["target_id"])
        ev = ", ".join(f"{r['rule_id']} {r['verdict']}" for r in d["content"]["results"] if r["verdict"] != "NA")
        fixture = " [FIXTURE]" if l2["is_fixture"] else ""
        lines.append(f"- [ ] {l2['title']}{fixture} (verified: {ev})")
    for d in blackboard.get_entries(session_id, level=3, kind="decision"):
        if d["content"].get("decision") == "coverage":
            lines += ["", f"<!-- {d['title']} -->"]
    h = ledger.head(session_id)
    lines += ["", f"<!-- grimoire-ledger-anchor seq={h['seq']} hash={h['hash']} -->"]
    return "\n".join(lines) + "\n"


def write_plan(session_id: str, out_path: str) -> str:
    """Append the plan to a tasks.md inside the workspace."""
    p = (ROOT / out_path).resolve()
    if not p.is_relative_to(ROOT) or p.suffix.lower() != ".md":
        raise ValueError("out_path must be a .md file inside the workspace")
    text = verified_plan(session_id)
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("a", encoding="utf-8") as f:
        f.write("\n" + text)
    return text


def verify(anchor_seq: int | None = None, anchor_hash: str | None = None) -> dict:
    anchor = {"seq": anchor_seq, "hash": anchor_hash} if anchor_seq is not None and anchor_hash else None
    return ledger.verify_chain(anchor)


def anchors() -> dict:
    return json.loads(ANCHORS.read_text(encoding="utf-8")) if ANCHORS.exists() else {}


def tamper(seq: int | None = None, forge: bool = False) -> dict:
    """Alter one payload on an in-memory COPY (never the DB). forge=True also rehashes the rest of the chain."""
    chain = copy.deepcopy(ledger.blocks())
    if not chain:
        raise ValueError("ledger is empty")
    real_head = {"seq": chain[-1]["seq"], "hash": chain[-1]["hash"]}
    seq = seq if seq and 1 <= seq <= len(chain) else max(1, len(chain) // 2)
    target = chain[seq - 1]
    target["payload"] = {**target["payload"], "tampered": True}
    if forge:
        prev = target["prev_hash"]
        for b in chain[seq - 1:]:
            b["prev_hash"] = prev
            b["hash"] = prev = ledger.block_hash(prev, b["seq"], b["ts"], b["event_type"], b["payload"])
    result = ledger.verify_blocks(chain, real_head)
    return {"tampered_seq": seq, "forged": forge, "anchor": real_head, **result}
