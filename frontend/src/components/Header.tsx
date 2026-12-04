import type { LiveStatus, Session } from "../types";

interface Props {
  onHome: () => void;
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

export function Header({ onHome, spec, onSpec, onRun, busy, live, session, fixture, connected, error }: Props) {
  const isLive = session?.mode === "live";
  return (
    <header className="border-b border-line bg-panel px-5 py-3">
      <div className="flex flex-wrap items-center gap-3">
        <button type="button" className="grimoire-brand" onClick={onHome} aria-label="GRIMOIRE home"><span className="brand-mark"><svg aria-hidden="true" viewBox="0 0 32 32" fill="none" stroke="currentColor" strokeWidth="1.5"><path d="M7 8l18 0-9 17L7 8m0 0 9 8 9-8M16 16v9"/><circle cx="7" cy="8" r="3" fill="#14221b"/><circle cx="25" cy="8" r="3" fill="#14221b"/><circle cx="16" cy="25" r="3" fill="#14221b"/><circle cx="16" cy="16" r="3" fill="#14221b"/></svg></span><span className="brand-copy"><strong>GRIMOIRE</strong><small>Blackboard intelligence</small></span></button>
        <label className="sr-only" htmlFor="spec">Spec</label>
        <select id="spec" value={spec} onChange={(e) => onSpec(e.target.value)} disabled={busy}
          className="rounded border border-line bg-card px-2 py-1.5 text-sm">
          <option value="auth">Authentication</option>
          <option value="upload">Secure file upload</option>
        </select>
        <button onClick={() => onRun("replay")} disabled={busy}
          className="depth-action depth-green rounded bg-accent px-3 py-1.5 text-sm font-semibold text-bg disabled:opacity-40">
          <svg className="action-icon" aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinejoin="round"><path d="m8 5 12 7-12 7z"/></svg> Run (replay)
        </button>
        <button onClick={() => onRun("live")} disabled={busy || !live?.enabled || !live.runs_left_today}
          title={live?.reason ?? `${live?.provider} ${live?.model}`}
          className="depth-action depth-violet rounded border border-violet px-3 py-1.5 text-sm font-semibold text-violet disabled:opacity-40">
          <svg className="action-icon" aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinejoin="round"><path d="m13 2-9 12h7l-1 8 10-12h-7z"/></svg> Live run (Groq)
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
