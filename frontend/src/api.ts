import type { AgendaItem, Anchor, Block, Entry, LiveStatus, Metrics, Session, VerifyResult } from "./types";

async function req<T>(path: string, init?: RequestInit): Promise<T> {
  const r = await fetch(path, { headers: { "Content-Type": "application/json" }, ...init });
  if (!r.ok) {
    const body = await r.json().catch(() => ({}));
    throw new Error(body.detail ?? `${r.status} ${r.statusText}`);
  }
  return r.json();
}

const post = (body: unknown) => ({ method: "POST", body: JSON.stringify(body) });

export const api = {
  sessions: () => req<Session[]>("/sessions"),
  createSession: (spec: string, mode: "replay" | "live") => req<Session>("/sessions", post({ spec, mode })),
  run: (id: string, max_ksis = 40) => req(`/sessions/${id}/run`, post({ max_ksis })),
  plan: (id: string) => req<{ markdown: string }>(`/sessions/${id}/plan`),
  entries: (id: string) => req<Entry[]>(`/sessions/${id}/entries`),
  agenda: (id: string) => req<AgendaItem[]>(`/sessions/${id}/agenda`),
  metrics: (id: string) => req<Metrics>(`/sessions/${id}/metrics`),
  ledger: (id: string) => req<Block[]>(`/ledger?session_id=${encodeURIComponent(id)}`),
  verify: (a?: { seq: number; hash: string }) =>
    req<VerifyResult>(a ? `/ledger/verify?anchor_seq=${a.seq}&anchor_hash=${a.hash}` : "/ledger/verify"),
  tamper: (seq: number, forge: boolean) => req<VerifyResult & { tampered_seq: number }>("/demo/tamper", post({ seq, forge })),
  anchors: () => req<Record<string, Anchor>>("/anchors"),
  benchmark: () => req<Record<string, any>>("/benchmark"),
  live: () => req<LiveStatus>("/live/status"),
};
