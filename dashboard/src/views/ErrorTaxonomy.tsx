import { useState } from "react";
import { NotRunYet, SmokeBadge, SystemName, TooltipBox } from "../components/common";
import { Card, CardBody, CardHeader } from "../components/ui/card";
import { pct } from "../lib/format";
import { ERROR_GROUPS, ERROR_META, ERROR_ORDER, SYSTEM_META } from "../lib/systems";
import { SYSTEM_IDS, type DashboardData, type ErrorType, type SystemId } from "../lib/types";

type Row =
  { id: SystemId; n: number; counts: Record<ErrorType, number>; total: number } | { id: SystemId; n: 0 };

function errorRows(data: DashboardData): Row[] {
  const ran: Row[] = [];
  const missing: Row[] = [];
  for (const id of SYSTEM_IDS) {
    const d = data.systems[id];
    if (!d) {
      missing.push({ id, n: 0 });
      continue;
    }
    const counts = Object.fromEntries(
      ERROR_ORDER.map((e) => [e, d.metrics.error_taxonomy[e] ?? 0]),
    ) as Record<ErrorType, number>;
    const total = ERROR_ORDER.reduce((s, e) => s + counts[e], 0);
    ran.push({ id, n: d.metrics.n, counts, total });
  }
  // Fewest wrong answers (as a share of questions) on top.
  ran.sort((a, b) => ("total" in a && "total" in b ? a.total / a.n - b.total / b.n : 0));
  return [...ran, ...missing];
}

export function ErrorTaxonomy({ data }: { data: DashboardData }) {
  const rows = errorRows(data);
  const ran = rows.filter((r): r is Extract<Row, { total: number }> => "total" in r);
  const smoke = ran.some((r) => data.systems[r.id]?.is_smoke);
  const max = Math.max(0.05, ...ran.map((r) => r.total / r.n));
  const [hover, setHover] = useState<{ id: SystemId; e: ErrorType } | null>(null);

  return (
    <Card>
      <CardHeader
        id="errors"
        title="What kind of mistakes each model makes"
        subtitle="Error taxonomy: share of test questions answered wrong, auto-tagged by mistake type. Fewest mistakes on top."
        actions={smoke ? <SmokeBadge /> : undefined}
      />
      <CardBody>
        {ran.length === 0 ? (
          <NotRunYet what="Run a notebook or drop a results JSON to see error types." />
        ) : (
          <>
            <Legend />
            <ul className="mt-4 space-y-3">
              {rows.map((r) => (
                <li
                  key={r.id}
                  className="relative grid grid-cols-1 items-center gap-x-4 gap-y-1 sm:grid-cols-[minmax(0,15rem)_1fr]"
                >
                  <SystemName id={r.id} swatch={false} />
                  {"total" in r ? (
                    <div className="flex items-center gap-2">
                      <div
                        className="flex h-6 overflow-hidden rounded-[4px]"
                        style={{ width: `${(r.total / r.n / max) * 88}%`, gap: 2 }}
                      >
                        {ERROR_ORDER.filter((e) => r.counts[e] > 0).map((e) => {
                          const on = hover?.id === r.id && hover.e === e;
                          return (
                            <span
                              key={e}
                              tabIndex={0}
                              role="img"
                              aria-label={`${SYSTEM_META[r.id].name}: ${ERROR_META[e].label}, ${pct(r.counts[e] / r.n)} of questions (${r.counts[e]} of ${r.n})`}
                              className="relative h-full outline-offset-2 transition-opacity focus-visible:outline-2 focus-visible:outline-ink"
                              style={{
                                flexGrow: r.counts[e],
                                flexBasis: 0,
                                minWidth: 3,
                                background: ERROR_META[e].color,
                                opacity: hover && !on ? 0.55 : 1,
                              }}
                              onMouseEnter={() => setHover({ id: r.id, e })}
                              onMouseLeave={() => setHover(null)}
                              onFocus={() => setHover({ id: r.id, e })}
                              onBlur={() => setHover(null)}
                            />
                          );
                        })}
                      </div>
                      <span className="tabular shrink-0 font-mono text-xs text-ink">
                        {r.total === 0 ? "No wrong answers" : pct(r.total / r.n, 0)}
                      </span>
                    </div>
                  ) : (
                    <div className="h-7">
                      <NotRunYet compact />
                    </div>
                  )}
                  {"total" in r && hover?.id === r.id && (
                    <div className="pointer-events-none absolute top-full right-0 z-10 mt-1" aria-hidden>
                      <TooltipBox
                        title={`${ERROR_META[hover.e].label} · ${ERROR_META[hover.e].group}`}
                        rows={[
                          ["Share of questions", pct(r.counts[hover.e] / r.n)],
                          ["Count", `${r.counts[hover.e]} of ${r.n}`],
                        ]}
                      />
                    </div>
                  )}
                </li>
              ))}
            </ul>
            <p className="mt-4 text-xs text-muted">
              Bar length = wrong answers as a % of all test questions. Hover or tab to a segment for the
              count.
            </p>
          </>
        )}
      </CardBody>
    </Card>
  );
}

function Legend() {
  return (
    <div className="flex flex-wrap gap-x-8 gap-y-3">
      {ERROR_GROUPS.map((g) => (
        <div key={g}>
          <div className="mb-1 text-xs font-medium text-ink">{g}</div>
          <ul className="flex flex-wrap gap-x-4 gap-y-1">
            {ERROR_ORDER.filter((e) => ERROR_META[e].group === g).map((e) => (
              <li
                key={e}
                className="inline-flex items-center gap-1.5 text-xs text-muted"
                title={ERROR_META[e].plain}
              >
                <span
                  aria-hidden
                  className="h-2.5 w-2.5 rounded-[3px]"
                  style={{ background: ERROR_META[e].color }}
                />
                {ERROR_META[e].label}
              </li>
            ))}
          </ul>
        </div>
      ))}
    </div>
  );
}
