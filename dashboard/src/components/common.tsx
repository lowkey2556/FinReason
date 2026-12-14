import { FlaskConical } from "lucide-react";
import { SMOKE_LABEL } from "../lib/loader";
import { SYSTEM_META } from "../lib/systems";
import type { SystemId } from "../lib/types";
import { Badge } from "./ui/badge";

export function SmokeBadge() {
  return (
    <Badge tone="smoke" title={SMOKE_LABEL}>
      <FlaskConical aria-hidden className="h-3 w-3" />
      SMOKE
    </Badge>
  );
}

export function NotRunYet({ what = "No results yet" }: { what?: string }) {
  return (
    <div className="flex h-full min-h-28 flex-col items-center justify-center gap-1 rounded-[var(--radius-md)] border border-dashed border-line bg-sunken px-4 py-6 text-center">
      <span className="text-sm font-medium text-ink">Not run yet</span>
      <span className="text-[12px] text-muted">{what}</span>
    </div>
  );
}

export function SystemName({ id, smoke }: { id: SystemId; smoke?: boolean }) {
  return (
    <span className="inline-flex items-center gap-2">
      <span aria-hidden className="h-2.5 w-2.5 rounded-[3px]" style={{ background: SYSTEM_META[id].color }} />
      <span className="font-mono text-[12px] text-ink">{SYSTEM_META[id].label}</span>
      {smoke && <SmokeBadge />}
    </span>
  );
}

/** Tooltip shell shared by all charts (text uses ink tokens, never series colours). */
export function TooltipBox({ title, rows }: { title: string; rows: [string, string][] }) {
  return (
    <div className="rounded-[var(--radius-sm)] border border-line bg-card px-3 py-2 text-[12px] shadow-lg">
      <div className="mb-1 font-medium text-ink">{title}</div>
      {rows.map(([k, v]) => (
        <div key={k} className="flex justify-between gap-4 text-muted">
          <span>{k}</span>
          <span className="tabular font-mono text-ink">{v}</span>
        </div>
      ))}
    </div>
  );
}
