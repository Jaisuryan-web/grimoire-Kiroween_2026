import type { LiveStatus, Metrics, Session } from "../types";

interface Props {
  spec: string;
  onSpec: (s: string) => void;
  onRun: (mode: "replay" | "live") => void;
  busy: boolean;
  live: LiveStatus | null;
  session: Session | null;
  metrics: Metrics | null;
  bench: Record<string, any> | null;
  connected: boolean;
  error: string | null;
}

const chips: [keyof Metrics, string][] = [
  ["proposals", "proposals"], ["objections", "objections"], ["rejections", "rejections"],
  ["accepted", "accepted"], ["conflicts", "conflicts"], ["unknowns", "unknowns"],
];

export function Header({ spec, onSpec, onRun, busy, live, session, metrics, bench, connected, error }: Props) {
  const isLive = session?.mode === "live";
  const b = bench?.[spec]?.pipelines;
  return (
    <header className="scanlines border-b border-line bg-panel px-5 py-3">
      <div className="flex flex-wrap items-center gap-3">
        <div className="mr-2">
          <h1 className="font-mono text-xl font-semibold tracking-[0.3em] text-accent">GRIMOIRE</h1>
          <p className="text-[11px] text-muted">Hearsay-II blackboard (1976) for AI agents</p>
        </div>
        <label className="sr-only" htmlFor="spec">Spec</label>
        <select id="spec" value={spec} onChange={(e) => onSpec(e.target.value)} disabled={busy}
          className="rounded border border-line bg-card px-2 py-1.5 text-sm">
          <option value="auth">auth spec</option>
          <option value="upload">upload spec</option>
        </select>
        <button onClick={() => onRun("replay")} disabled={busy}
          className="rounded bg-accent px-3 py-1.5 text-sm font-semibold text-bg disabled:opacity-40">
          Run (replay)
        </button>
        <button onClick={() => onRun("live")} disabled={busy || !live?.enabled || !live.runs_left_today}
          title={live?.reason ?? `${live?.provider} ${live?.model}`}
          className="rounded border border-violet px-3 py-1.5 text-sm font-semibold text-violet disabled:opacity-40">
          Live run (Groq)
        </button>
        <span className={`rounded px-2 py-1 font-mono text-xs font-semibold ${isLive ? "bg-violet text-bg" : "bg-line text-accent"}`}>
          {isLive ? "LIVE" : "REPLAY"}
        </span>
        <span className="text-xs text-muted">
          {live?.enabled ? `${live.runs_left_today} live runs left today` : `live off${live?.reason ? `: ${live.reason}` : ""}`}
        </span>
        <span className={`ml-auto text-xs ${connected ? "text-accent" : "text-err"}`}>
          {connected ? "● connected" : "● reconnecting"}
        </span>
      </div>
      <div className="mt-2 flex flex-wrap items-center gap-2">
        <span className="font-mono text-xs text-muted">{session ? `${session.id} · ${session.status}` : "no session"}</span>
        {chips.map(([k, label]) => (
          <span key={k} className="rounded border border-line bg-card px-2 py-0.5 text-xs">
            <b className="font-mono text-accent">{metrics?.[k] ?? 0}</b> {label}
          </span>
        ))}
        {metrics && (
          <span className="rounded border border-line bg-card px-2 py-0.5 text-xs">
            <b className="font-mono text-accent">{metrics.requirements_covered}/{metrics.requirements_total}</b> requirements
          </span>
        )}
        <span className="ml-auto rounded border border-violet/40 px-2 py-0.5 text-xs">
          {b ? (
            <>benchmark ({bench![spec].model}, median of {bench![spec].runs}) · violations remaining:{" "}
              baseline <b className="font-mono text-err">{b.baseline.violations_remaining.median}</b> vs GRIMOIRE{" "}
              <b className="font-mono text-accent">{b.grimoire.violations_remaining.median}</b></>
          ) : "benchmark: not recorded yet"}
        </span>
      </div>
      {error && <p role="alert" className="mt-2 text-sm text-err">{error}</p>}
    </header>
  );
}
