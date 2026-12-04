import type { AgendaItem, Block, Entry, Metrics, Session, VerifyResult } from "./types";

export interface State {
  session: Session | null;
  entries: Record<string, Entry>;
  agenda: AgendaItem[];
  ledger: Block[];
  metrics: Metrics | null;
  verify: VerifyResult | null;
  flash: Record<string, "reject" | "accept">;
  lastLlm: { provider: string; model: string; tokens: number } | null;
}

export type Action =
  | { type: "load"; session: Session; entries: Entry[]; agenda: AgendaItem[]; ledger: Block[]; metrics: Metrics }
  | { type: "ledger"; ledger: Block[] }
  | { type: "verify"; verify: VerifyResult | null }
  | { type: "unflash"; id: string }
  | { type: "event"; event: any };

export const initial: State = {
  session: null, entries: {}, agenda: [], ledger: [], metrics: null, verify: null, flash: {}, lastLlm: null,
};

export function reducer(s: State, a: Action): State {
  switch (a.type) {
    case "load":
      return {
        ...initial, session: a.session, agenda: a.agenda, ledger: a.ledger, metrics: a.metrics,
        entries: Object.fromEntries(a.entries.map((e) => [e.id, e])),
      };
    case "ledger":
      return { ...s, ledger: a.ledger };
    case "verify":
      return { ...s, verify: a.verify };
    case "unflash": {
      const flash = { ...s.flash };
      delete flash[a.id];
      return { ...s, flash };
    }
    case "event":
      return onEvent(s, a.event);
  }
}

function onEvent(s: State, ev: any): State {
  if (!s.session || ev.session_id !== s.session.id) return s;
  switch (ev.type) {
    case "entry.created":
    case "entry.updated": {
      const e: Entry = ev.entry;
      const flash = { ...s.flash };
      if (ev.type === "entry.updated" && e.level === 2 && e.status === "accepted") flash[e.id] = "accept";
      return { ...s, entries: { ...s.entries, [e.id]: e }, flash, verify: null };
    }
    case "agenda.updated":
      return { ...s, agenda: ev.agenda };
    case "ksi.started":
      return s.session.status === "running" ? s : { ...s, session: { ...s.session, status: "running" } };
    case "rule.fired":
      return ev.verdict === "FAIL" ? { ...s, flash: { ...s.flash, [ev.entry_id]: "reject" } } : s;
    case "llm.call":
      return { ...s, lastLlm: { provider: ev.provider, model: ev.model, tokens: ev.tokens } };
    case "session.done":
      return { ...s, metrics: ev.metrics, session: { ...s.session, status: ev.status ?? "done" } };
    default:
      return s;
  }
}
