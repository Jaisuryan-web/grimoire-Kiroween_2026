import type { AgendaItem } from "../types";

const STATE: Record<string, string> = {
  queued: "text-ink", running: "ksi-running text-violet", done: "text-muted", rejected: "text-err/80",
};

export function Agenda({ items }: { items: AgendaItem[] }) {
  const sorted = [...items].sort((a, b) =>
    (a.state === "running" ? -1 : 0) - (b.state === "running" ? -1 : 0) ||
    Number(a.state !== "queued") - Number(b.state !== "queued") || b.priority - a.priority);
  return (
    <section className="flex min-h-0 flex-col rounded-lg border border-line bg-panel" aria-label="Agenda">
      <h2 className="border-b border-line px-2 py-1.5 font-mono text-xs text-accent">
        Agenda <span className="text-muted">· focus of control</span>
      </h2>
      <ol className="flex-1 space-y-1 overflow-y-auto p-2">
        {sorted.map((i) => (
          <li key={i.id} title={i.reason ?? undefined}
            className={`rounded border border-line px-2 py-1 text-xs ${STATE[i.state]}`}>
            <div className="flex items-center gap-2">
              <span className="font-mono text-[10px] text-muted">KSI {i.id.split(":").pop()}</span>
              <span className="font-medium">{i.ks}</span>
              <span className="ml-auto font-mono">{i.priority.toFixed(2)}</span>
            </div>
            <div className="flex gap-2 text-[10px] text-muted">
              <span className="font-mono">on {i.trigger_entry.split(":").pop()}</span>
              <span className="ml-auto">{i.state}</span>
            </div>
            {i.state === "rejected" && i.reason && <p className="truncate text-[10px] text-err/80">{i.reason}</p>}
          </li>
        ))}
        {!items.length && <li className="text-xs text-muted">Agenda empty.</li>}
      </ol>
      <p className="border-t border-line p-2 text-[10px] text-muted">
        priority = rate × level weight × (1 − staleness)
      </p>
    </section>
  );
}
