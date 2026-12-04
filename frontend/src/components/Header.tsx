import type { LiveStatus, Session } from "../types";

interface Props {
  spec: string;
  onSpec: (s: string) => void;
  onRun: (mode: "replay" | "live") => void;
  busy: boolean;
  live: LiveStatus | null;
  session: Session | null;
  fixture: boolean;
  connected: boolean;
  error: string | null;
}

export function Header({ spec, onSpec, onRun, busy, live, session, fixture, connected, error }: Props) {
  const isLive = session?.mode === "live";
  return (
    <header className="border-b border-line bg-panel px-5 py-3">
      <div className="flex flex-wrap items-center gap-3">
        <div className="mr-2">
          <h1 className="font-mono text-xl font-semibold tracking-[0.3em] text-accent">GRIMOIRE</h1>
          <p className="text-[11px] text-muted">Hearsay-II inspired · multi-agent intelligence</p>
        </div>
        <label className="sr-only" htmlFor="spec">Spec</label>
        <select id="spec" value={spec} onChange={(e) => onSpec(e.target.value)} disabled={busy}
          className="rounded border border-line bg-card px-2 py-1.5 text-sm">
          <option value="auth">Authentication</option>
          <option value="upload">Secure file upload</option>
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
          {live?.enabled ? `${live.runs_left_today} live runs left today` : "Live unavailable"}
        </span>
        <span className={`ml-auto text-xs ${connected ? "text-accent" : "text-err"}`}>
          {connected ? "● connected" : "● reconnecting"}
        </span>
      </div>
      {fixture && <details className="mt-2 text-xs text-warn">
        <summary className="cursor-pointer w-fit">Demo fixture · disclosure</summary>
        <p className="mt-1 max-w-3xl">The LegacyAgent proposal is a seeded test proposal (no LLM). Other model proposals {isLive ? "use live inference" : "use recorded responses"}.</p>
      </details>}
      {error && <p role="alert" className="mt-2 text-sm text-err">{error}</p>}
    </header>
  );
}
