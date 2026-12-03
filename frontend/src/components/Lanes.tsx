import type { Entry } from "../types";

const LEVELS = ["L0 Requirement", "L1 Design", "L2 Implementation", "L3 Decision"];
const STATUS: Record<string, string> = {
  open: "border-line", accepted: "border-accent", rejected: "border-err", superseded: "border-line opacity-45",
};
const short = (id: string) => id.split(":").pop();

function Badge({ rule }: { rule: string }) {
  const [id, v] = rule.split(":");
  const c = v === "PASS" ? "text-accent border-accent/40" : v === "FAIL" ? "text-err border-err/60" : "text-warn border-warn/50";
  return <span className={`rounded border px-1 font-mono text-[10px] ${c}`}>{id} {v}</span>;
}

function Card({ e, flash }: { e: Entry; flash?: "reject" | "accept" }) {
  const anim = flash === "reject" ? "flash-reject" : flash === "accept" ? "flash-accept" : "";
  const c = e.content;
  const detail = c.approach ?? c.api ?? c.text ?? c.reason ?? (c.decision === "coverage" ? null : c.decision);
  return (
    <article className={`card-enter rounded-md border-l-4 border bg-card p-2 ${STATUS[e.status]} ${anim}`}>
      <div className="flex items-center gap-1.5 text-[10px] text-muted">
        <span className="font-mono">{short(e.id)}</span>
        {e.target_id && <span className="font-mono">→ {short(e.target_id)}</span>}
        <span className="text-violet">{e.author_ks}</span>
        <span className="ml-auto font-mono">{e.confidence.toFixed(2)}</span>
        <span className={e.status === "rejected" ? "text-err" : e.status === "accepted" ? "text-accent" : ""}>{e.status}</span>
      </div>
      <h3 className="mt-0.5 text-[13px] font-medium leading-snug">
        {e.is_fixture && <span className="mr-1 rounded bg-warn px-1 font-mono text-[10px] text-bg">FIXTURE</span>}
        {e.kind === "objection" && <span className="mr-1 text-warn">⚑</span>}
        {e.title}
      </h3>
      {detail && <p className="mt-0.5 line-clamp-2 text-[11px] text-muted">{String(detail)}</p>}
      {(c.database || c.password_storage) && (
        <p className="mt-0.5 font-mono text-[10px] text-muted">
          {c.database && `db=${c.database} `}{c.password_storage && `pw=${c.password_storage}`}
        </p>
      )}
      {e.rule_ids.length > 0 && (
        <div className="mt-1 flex flex-wrap gap-1">{e.rule_ids.map((r) => <Badge key={r} rule={r} />)}</div>
      )}
    </article>
  );
}

export function Lanes({ entries, flash }: { entries: Entry[]; flash: Record<string, "reject" | "accept"> }) {
  return (
    <section className="grid min-h-0 grid-cols-4 grid-rows-[minmax(0,1fr)] gap-2" aria-label="Blackboard">
      {LEVELS.map((name, lvl) => {
        const items = entries.filter((e) => e.level === lvl);
        return (
          <div key={lvl} className="flex min-h-0 flex-col rounded-lg border border-line bg-panel">
            <h2 className="border-b border-line px-2 py-1.5 font-mono text-xs text-accent">
              {name} <span className="text-muted">({items.length})</span>
            </h2>
            <div className="flex-1 space-y-2 overflow-y-auto p-2">
              {items.map((e) => <Card key={e.id} e={e} flash={flash[e.id]} />)}
            </div>
          </div>
        );
      })}
    </section>
  );
}
