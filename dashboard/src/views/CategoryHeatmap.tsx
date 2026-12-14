import { NotRunYet, SmokeBadge } from "../components/common";
import { Card, CardBody, CardHeader } from "../components/ui/card";
import { pct } from "../lib/format";
import { CATEGORY_LABELS, CATEGORY_META, SYSTEM_META } from "../lib/systems";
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
    <Card className="min-w-0">
      <CardHeader
        id="heatmap"
        title="Which topics each model handles"
        subtitle="Accuracy by question category × model. Darker is better; every cell is labelled. Scroll sideways on small screens."
        actions={systems.some((id) => data.systems[id]?.is_smoke) ? <SmokeBadge /> : undefined}
      />
      <CardBody>
        {systems.length === 0 ? (
          <NotRunYet />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full border-separate border-spacing-[2px] text-xs">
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
                      <span className="block text-xs text-ink" title={SYSTEM_META[id].name}>
                        {SYSTEM_META[id].short}
                      </span>
                      <span className="block font-mono text-[11px] font-normal text-muted">
                        {SYSTEM_META[id].code}
                      </span>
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
                      <span title={CATEGORY_META[cat]?.plain}>{CATEGORY_LABELS[cat]}</span>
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
                          title={`${SYSTEM_META[id].name} · ${CATEGORY_LABELS[cat]}: ${pct(g.accuracy)} of ${g.n}`}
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
            <div className="mt-3 flex items-center gap-2 text-xs text-muted" aria-hidden>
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
