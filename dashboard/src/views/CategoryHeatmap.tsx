import { NotRunYet, SmokeBadge } from "../components/common";
import { Card, CardBody, CardHeader } from "../components/ui/card";
import { pct } from "../lib/format";
import { CATEGORY_LABELS, SYSTEM_META } from "../lib/systems";
import { SYSTEM_IDS, type DashboardData } from "../lib/types";

/** Sequential single-hue ramp: --seq-100 (0%) -> --seq-400 -> --seq-700 (100%). */
function cellColor(acc: number): string {
  const a = Math.max(0, Math.min(1, acc));
  return a < 0.5
    ? `color-mix(in oklab, var(--seq-100) ${100 - a * 200}%, var(--seq-400))`
    : `color-mix(in oklab, var(--seq-400) ${200 - a * 200}%, var(--seq-700))`;
}

export function CategoryHeatmap({ data }: { data: DashboardData }) {
  const systems = SYSTEM_IDS.filter((id) => data.systems[id]);
  const categories = Object.keys(CATEGORY_LABELS);

  return (
    <Card>
      <CardHeader
        id="heatmap"
        title="Category × system"
        subtitle="Accuracy per IndiaFinBench category. Darker is better; every cell is labelled."
      />
      <CardBody>
        {systems.length === 0 ? (
          <NotRunYet />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full border-separate border-spacing-[2px] text-[12px]">
              <caption className="sr-only">Accuracy by category and system</caption>
              <thead>
                <tr>
                  <th
                    className="sticky left-0 bg-card px-2 py-1 text-left font-medium text-muted"
                    scope="col"
                  >
                    Category
                  </th>
                  {systems.map((id) => (
                    <th key={id} scope="col" className="px-1 py-1 text-center font-medium whitespace-nowrap">
                      <span className="font-mono text-[11px] text-ink">{SYSTEM_META[id].label}</span>
                      {data.systems[id]?.is_smoke && (
                        <div className="mt-0.5">
                          <SmokeBadge />
                        </div>
                      )}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {categories.map((cat) => (
                  <tr key={cat}>
                    <th
                      scope="row"
                      className="sticky left-0 bg-card px-2 py-1 text-left font-normal whitespace-nowrap text-ink"
                    >
                      {CATEGORY_LABELS[cat]}
                    </th>
                    {systems.map((id) => {
                      const g = data.systems[id]?.metrics.by_category[cat];
                      if (!g)
                        return (
                          <td key={id} className="rounded bg-sunken text-center text-muted">
                            –
                          </td>
                        );
                      const dark = g.accuracy > 0.55;
                      return (
                        <td
                          key={id}
                          title={`${SYSTEM_META[id].label} · ${CATEGORY_LABELS[cat]}: ${pct(g.accuracy)} of ${g.n}`}
                          className="h-10 min-w-16 rounded-[4px] text-center font-mono tabular"
                          style={{
                            background: cellColor(g.accuracy),
                            color: dark ? "var(--surface-card)" : "var(--ink)",
                          }}
                        >
                          {pct(g.accuracy, 0)}
                        </td>
                      );
                    })}
                  </tr>
                ))}
              </tbody>
            </table>
            <div className="mt-3 flex items-center gap-2 text-[11px] text-muted" aria-hidden>
              <span>0%</span>
              <span
                className="h-2 w-40 rounded-full"
                style={{
                  background: "linear-gradient(90deg, var(--seq-100), var(--seq-400), var(--seq-700))",
                }}
              />
              <span>100%</span>
            </div>
          </div>
        )}
      </CardBody>
    </Card>
  );
}
