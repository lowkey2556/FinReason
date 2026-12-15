import { NotRunYet, SmokeBadge, SystemName } from "../components/common";
import { Card, CardBody, CardHeader } from "../components/ui/card";
import { pct } from "../lib/format";
import { CI_METHOD_SHORT, ciOf, halfWidth, significant } from "../lib/stats";
import { SYSTEM_META } from "../lib/systems";
import { SYSTEM_IDS, type DashboardData, type SystemId } from "../lib/types";

interface Row {
  id: SystemId;
  acc: number;
  ci: [number, number];
  n: number;
  smoke: boolean;
  ns: boolean;
}

const TICKS = [0, 0.25, 0.5, 0.75, 1];
const at = (x: number) => `${Math.max(0, Math.min(1, x)) * 100}%`;

export function AccuracyBySystem({ data }: { data: DashboardData }) {
  const rows: Row[] = SYSTEM_IDS.flatMap((id) => {
    const d = data.systems[id];
    const b = data.systems.base_small;
    const ns = !!d && !!b && id !== "base_small" && !significant(d, b);
    return d ? [{ id, acc: d.metrics.accuracy, ci: ciOf(d), n: d.metrics.n, smoke: d.is_smoke, ns }] : [];
  }).sort((a, b) => b.acc - a.acc);
  const missing = SYSTEM_IDS.filter((id) => !data.systems[id]);
  const base = rows.find((r) => r.id === "base_small");
  const smoke = rows.some((r) => r.smoke);

  return (
    <Card className="min-w-0">
      <CardHeader
        id="accuracy"
        title="How often each model gets the answer right"
        subtitle={`Accuracy on the held-out questions, best first. Whiskers: ${CI_METHOD_SHORT}.`}
        actions={smoke ? <SmokeBadge /> : undefined}
      />
      <CardBody>
        {rows.length === 0 ? (
          <NotRunYet what="Run a notebook or drop a results JSON to see accuracy." />
        ) : (
          <>
            <div className="grid grid-cols-1 gap-x-4 sm:grid-cols-[minmax(0,15rem)_1fr]">
              <div className="hidden sm:block" />
              <div className="relative mr-[8.5rem] mb-1 h-4 font-mono text-xs text-muted" aria-hidden>
                {TICKS.map((t) => (
                  <span key={t} className="tabular absolute -translate-x-1/2" style={{ left: at(t) }}>
                    {pct(t, 0)}
                  </span>
                ))}
              </div>
            </div>
            <ul className="space-y-3">
              {rows.map((r) => {
                const meta = SYSTEM_META[r.id];
                const ns = r.ns;
                return (
                  <li
                    key={r.id}
                    className="grid grid-cols-1 items-center gap-x-4 gap-y-1 sm:grid-cols-[minmax(0,15rem)_1fr]"
                  >
                    <SystemName id={r.id} />
                    <div className="flex items-center gap-2">
                      <div className="relative h-7 flex-1">
                        {TICKS.map((t) => (
                          <span
                            key={t}
                            aria-hidden
                            className="absolute inset-y-0 w-px bg-gridline"
                            style={{ left: at(t) }}
                          />
                        ))}
                        <div
                          className="absolute inset-y-0.5 left-0 rounded-r-[4px]"
                          title={`${meta.name}: ${pct(r.acc)} (95% CI ${pct(r.ci[0])}–${pct(r.ci[1])}) on ${r.n} questions`}
                          style={{
                            width: at(r.acc),
                            background: meta.color,
                            opacity: r.smoke ? 0.45 : 1,
                            // base models dashed, trained models solid
                            outline: meta.kind === "base" ? "1.5px dashed var(--ink-muted)" : undefined,
                            outlineOffset: -1.5,
                          }}
                        />
                        {/* 95% CI whisker */}
                        <span
                          aria-hidden
                          className="absolute top-1/2 h-px -translate-y-1/2 bg-ink"
                          style={{ left: at(r.ci[0]), width: `calc(${at(r.ci[1])} - ${at(r.ci[0])})` }}
                        />
                        {r.ci.map((c, i) => (
                          <span
                            key={i}
                            aria-hidden
                            className="absolute top-1/2 h-3 w-px -translate-y-1/2 bg-ink"
                            style={{ left: at(c) }}
                          />
                        ))}
                        {base && (
                          <span
                            aria-hidden
                            className="absolute -inset-y-1.5 border-l-[1.5px] border-dashed border-muted"
                            style={{ left: at(base.acc) }}
                          />
                        )}
                      </div>
                      <span className="w-32 shrink-0 font-mono text-xs leading-tight whitespace-nowrap text-ink">
                        <span className="tabular">
                          {pct(r.acc)} ± {(halfWidth(r.ci) * 100).toFixed(1)}
                        </span>
                        {ns && (
                          <span
                            className="block text-muted"
                            title="The paired 95% bootstrap interval of the difference from the untrained small model includes zero"
                          >
                            not significant
                          </span>
                        )}
                      </span>
                    </div>
                  </li>
                );
              })}
              {missing.map((id) => (
                <li
                  key={id}
                  className="grid grid-cols-1 items-center gap-x-4 gap-y-1 sm:grid-cols-[minmax(0,15rem)_1fr]"
                >
                  <SystemName id={id} />
                  <div className="mr-[8.5rem] h-7">
                    <NotRunYet compact />
                  </div>
                </li>
              ))}
            </ul>
            <p className="mt-4 flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-muted">
              {base && (
                <span className="inline-flex items-center gap-1.5">
                  <span aria-hidden className="h-3 border-l-[1.5px] border-dashed border-muted" />
                  Untrained small model ({pct(base.acc)})
                </span>
              )}
              <span className="inline-flex items-center gap-1.5">
                <span
                  aria-hidden
                  className="h-2.5 w-4 rounded-[2px] outline-[1.5px] outline-muted outline-dashed"
                />
                Base model (not trained by us)
              </span>
              <span>
                "Not significant": compared question by question with the untrained small model, the 95%
                interval of the difference includes zero.
              </span>
            </p>
          </>
        )}
      </CardBody>
    </Card>
  );
}
