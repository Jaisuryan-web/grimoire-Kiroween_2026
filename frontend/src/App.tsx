import { useCallback, useEffect, useMemo, useReducer, useRef, useState } from "react";
import { api } from "./api";
import { Agenda } from "./components/Agenda";
import { Header } from "./components/Header";
import { Lanes } from "./components/Lanes";
import { LedgerPanel } from "./components/LedgerPanel";
import { useEvents } from "./hooks/useEvents";
import { initial, reducer } from "./state";
import type { Anchor, LiveStatus } from "./types";

export default function App() {
  const [s, dispatch] = useReducer(reducer, initial);
  const [spec, setSpec] = useState("auth");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [live, setLive] = useState<LiveStatus | null>(null);
  const [bench, setBench] = useState<Record<string, any> | null>(null);
  const [anchors, setAnchors] = useState<Record<string, Anchor>>({});
  const ledgerTimer = useRef<number>();
  const sessionId = s.session?.id;

  const load = useCallback(async (id: string) => {
    const [sessions, entries, agenda, ledger, metrics] = await Promise.all([
      api.sessions(), api.entries(id), api.agenda(id), api.ledger(id), api.metrics(id)]);
    const session = sessions.find((x) => x.id === id)!;
    dispatch({ type: "load", session, entries, agenda, ledger, metrics });
  }, []);

  const refreshLedger = useCallback(() => {
    window.clearTimeout(ledgerTimer.current);
    ledgerTimer.current = window.setTimeout(() => {
      if (sessionId) api.ledger(sessionId).then((ledger) => dispatch({ type: "ledger", ledger })).catch(() => {});
    }, 250);
  }, [sessionId]);

  const connected = useEvents((ev) => {
    dispatch({ type: "event", event: ev });
    if (ev.session_id === sessionId && (ev.ledger_seq || ev.type === "session.done")) refreshLedger();
    if (ev.session_id === sessionId && ev.type === "session.done") {
      setBusy(false);
      api.live().then(setLive).catch(() => {});
    }
  });

  // Open the latest session for the selected spec.
  useEffect(() => {
    api.sessions().then((all) => {
      const latest = all.find((x) => x.spec_name === spec);
      if (latest) return load(latest.id);
    }).catch((e) => setError(String(e.message ?? e)));
  }, [spec, load]);

  useEffect(() => {
    api.live().then(setLive).catch(() => {});
    api.benchmark().then((b) => setBench(b.available ? b : null)).catch(() => {});
    api.anchors().then(setAnchors).catch(() => {});
  }, []);

  // Fade rejection/acceptance flashes after the animation.
  useEffect(() => {
    const ids = Object.keys(s.flash);
    if (!ids.length) return;
    const t = window.setTimeout(() => ids.forEach((id) => dispatch({ type: "unflash", id })), 2200);
    return () => window.clearTimeout(t);
  }, [s.flash]);

  const run = async (mode: "replay" | "live") => {
    setError(null);
    setBusy(true);
    try {
      const sess = await api.createSession(spec, mode);
      await load(sess.id);
      await api.run(sess.id);
    } catch (e: any) {
      setError(e.message ?? String(e));
      setBusy(false);
    }
    api.live().then(setLive).catch(() => {});
  };

  const anchor = useMemo(() => {
    const a = Object.values(anchors).find((x) => x.session_id === sessionId);
    if (a) return { seq: a.seq, hash: a.hash, source: "anchors.json (Git)" };
    const last = s.ledger[s.ledger.length - 1];
    return last ? { seq: last.seq, hash: last.hash, source: "session head (in DB)" } : null;
  }, [anchors, sessionId, s.ledger]);

  const verify = async () => {
    try {
      const r = await api.verify(anchor ?? undefined);
      dispatch({ type: "verify", verify: { ...r, source: anchor?.source } });
    } catch (e: any) { setError(e.message); }
  };

  const tamper = async (forge: boolean) => {
    if (!s.ledger.length) return;
    try {
      const target = s.ledger[Math.floor(s.ledger.length / 2)].seq;
      const r = await api.tamper(target, forge);
      dispatch({ type: "verify", verify: { ...r, simulated: true, forged: forge } });
    } catch (e: any) { setError(e.message); }
  };

  const entries = useMemo(() => Object.values(s.entries), [s.entries]);

  return (
    <div className="flex h-full min-w-[1200px] flex-col">
      <Header spec={spec} onSpec={setSpec} onRun={run} busy={busy} live={live} session={s.session}
        metrics={s.metrics} bench={bench} connected={connected} error={error} />
      {s.session && entries.some((e) => e.is_fixture) && (
        <p className="bg-warn/10 px-5 py-1 text-xs text-warn">
          FIXTURE: the LegacyAgent proposal is a disclosed, seeded test proposal (no LLM). All other proposals come from the model{s.session.mode === "replay" ? " (recorded responses replayed)" : ""}.
        </p>
      )}
      <main className="grid min-h-0 flex-1 gap-2 p-2" style={{ gridTemplateColumns: "55fr 20fr 25fr", gridTemplateRows: "minmax(0, 1fr)" }}>
        <Lanes entries={entries} flash={s.flash} />
        <Agenda items={s.agenda} />
        <LedgerPanel blocks={s.ledger} verify={s.verify} anchorSource={anchor?.source ?? "none"}
          onVerify={verify} onTamper={tamper} onClear={() => dispatch({ type: "verify", verify: null })} />
      </main>
      <footer className="border-t border-line px-5 py-1 text-[10px] text-muted">
        Rules enforce selected constraints only; they do not prove code correct or secure. Ledger is tamper-evident, not tamper-proof.
        {s.lastLlm && <span className="float-right font-mono">last LLM call: {s.lastLlm.provider} · {s.lastLlm.model} · {s.lastLlm.tokens} tokens</span>}
      </footer>
    </div>
  );
}
