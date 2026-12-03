import type { Block, VerifyResult } from "../types";

interface Props {
  blocks: Block[];
  verify: VerifyResult | null;
  anchorSource: string;
  onVerify: () => void;
  onTamper: (forge: boolean) => void;
  onClear: () => void;
}

export function LedgerPanel({ blocks, verify, anchorSource, onVerify, onTamper, onClear }: Props) {
  const broken = verify?.broken_seq ?? null;
  const anchorBad = verify?.anchor_ok === false;
  const head = blocks.length ? blocks[blocks.length - 1].seq : 0;
  const isBad = (seq: number) => (broken !== null && seq >= broken) || (anchorBad && broken === null && seq === head);
  return (
    <section className="flex min-h-0 flex-col rounded-lg border border-line bg-panel" aria-label="Ledger">
      <h2 className="border-b border-line px-2 py-1.5 font-mono text-xs text-accent">
        Ledger <span className="text-muted">· SHA-256 chain</span>
      </h2>
      <div className="flex flex-wrap gap-1.5 border-b border-line p-2">
        <button onClick={onVerify} className="rounded bg-accent px-2 py-1 text-xs font-semibold text-bg">Verify</button>
        <button onClick={() => onTamper(false)} className="rounded border border-err px-2 py-1 text-xs text-err">
          Simulate tamper
        </button>
        <button onClick={() => onTamper(true)} className="rounded border border-err px-2 py-1 text-xs text-err"
          title="Tamper and recompute every later hash: only the external anchor catches it">
          Forge chain
        </button>
        {verify && <button onClick={onClear} className="text-xs text-muted underline">clear</button>}
      </div>
      {verify && (
        <div role="status" className={`border-b border-line p-2 text-xs ${verify.ok ? "text-accent" : "text-err"}`}>
          {verify.simulated && <span className="mr-1 rounded bg-err px-1 text-[10px] text-bg">SIMULATED COPY</span>}
          {verify.ok ? "✓ chain intact" : broken !== null ? `✗ chain broken at seq ${broken}` : "✗ chain recomputes but anchor mismatch"}
          <span className="block text-[10px] text-muted">
            {verify.length} blocks · anchor ({anchorSource}): {verify.anchor_ok === null ? "not checked" : verify.anchor_ok ? "match" : "MISMATCH"}
          </span>
        </div>
      )}
      <ol className="flex-1 space-y-1 overflow-y-auto p-2 font-mono text-[11px]">
        {[...blocks].reverse().map((b) => (
          <li key={b.seq} className={`rounded border px-2 py-1 ${isBad(b.seq) ? "border-err bg-err/10 text-err" : "border-line"}`}>
            <div className="flex gap-2">
              <span className="text-violet">#{b.seq}</span>
              <span>{b.event_type}</span>
              <span className="ml-auto text-muted">{b.hash.slice(0, 10)}</span>
            </div>
            {isBad(b.seq) && <span className="text-[10px]">chain broken</span>}
          </li>
        ))}
      </ol>
    </section>
  );
}
