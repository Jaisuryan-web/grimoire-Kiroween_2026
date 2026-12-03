export type Status = "open" | "accepted" | "rejected" | "superseded";

export interface Entry {
  id: string;
  session_id: string;
  level: number;
  kind: "fact" | "hypothesis" | "objection" | "decision";
  target_id: string | null;
  title: string;
  content: Record<string, any>;
  author_ks: string;
  contradicts: string[];
  confidence: number;
  status: Status;
  rule_ids: string[];
  is_fixture: boolean;
  created_at: string;
}

export interface AgendaItem {
  id: string;
  ks: string;
  trigger_entry: string;
  priority: number;
  state: "queued" | "running" | "done" | "rejected";
  reason?: string | null;
}

export interface Block {
  seq: number;
  session_id: string | null;
  ts: string;
  event_type: string;
  hash: string;
  prev_hash: string;
}

export interface Session {
  id: string;
  spec_name: string;
  mode: string;
  status: string;
  provider?: string;
  model?: string;
}

export interface Metrics {
  proposals: number;
  objections: number;
  rejections: number;
  accepted: number;
  conflicts: number;
  unknowns: number;
  violations_remaining: number;
  requirements_covered: number;
  requirements_total: number;
  fixtures: number;
  llm_calls: number;
  tokens: number;
}

export interface VerifyResult {
  ok: boolean;
  broken_seq: number | null;
  anchor_ok: boolean | null;
  length: number;
  head: string;
  source?: string;
  simulated?: boolean;
  forged?: boolean;
}

export interface LiveStatus {
  enabled: boolean;
  runs_left_today: number;
  provider: string;
  model: string;
  reason: string | null;
}

export interface Anchor {
  session_id: string;
  seq: number;
  hash: string;
}
