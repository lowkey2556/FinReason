import { CircleDashed, FlaskConical } from "lucide-react";
import { SMOKE_LABEL } from "../lib/loader";
import { SYSTEM_META } from "../lib/systems";
import type { SystemId } from "../lib/types";
import { Badge } from "./ui/badge";

export function SmokeBadge() {
  return (
    <Badge tone="smoke" title={SMOKE_LABEL}>
      <FlaskConical aria-hidden className="h-3 w-3" />
      Smoke test
    </Badge>
  );
}

/** Designed empty state: dashed outline, muted icon, clear label. */
export function NotRunYet({ what = "No results yet", compact }: { what?: string; compact?: boolean }) {
  return (
    <div
      className={
        "flex items-center justify-center gap-2 rounded-[var(--radius-md)] border border-dashed border-line bg-sunken text-center " +
        (compact ? "h-full min-h-7 px-3 py-1" : "min-h-28 flex-col px-4 py-6")
      }
    >
      <CircleDashed aria-hidden className={compact ? "h-3.5 w-3.5 text-muted" : "h-5 w-5 text-muted"} />
      <span className="text-sm font-medium text-ink">Not run yet</span>
      {!compact && <span className="text-xs text-muted">{what}</span>}
    </div>
  );
}

/** Friendly name first, code name as small secondary text. */
export function SystemName({
  id,
  smoke,
  swatch = true,
}: {
  id: SystemId;
  smoke?: boolean;
  swatch?: boolean;
}) {
  const m = SYSTEM_META[id];
  return (
    <span className="inline-flex min-w-0 items-start gap-2">
      {swatch && (
        <span
          aria-hidden
          className="mt-1 h-2.5 w-2.5 shrink-0 rounded-[3px]"
          style={{ background: m.color }}
        />
      )}
      <span className="flex min-w-0 flex-col leading-tight">
        <span className="text-sm text-ink">{m.name}</span>
        <span className="font-mono text-xs text-muted">{m.code}</span>
      </span>
      {smoke && <SmokeBadge />}
    </span>
  );
}

/** Tooltip shell shared by all charts (text uses ink tokens, never series colours). */
export function TooltipBox({ title, rows }: { title: string; rows: [string, string][] }) {
  return (
    <div className="rounded-[var(--radius-sm)] border border-line bg-card px-3 py-2 text-xs shadow-lg">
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
