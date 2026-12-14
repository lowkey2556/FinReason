import { motion } from "framer-motion";
import { Cpu, Gauge, Trophy, Wallet } from "lucide-react";
import { SmokeBadge } from "../components/common";
import { Term } from "../components/Term";
import { Card } from "../components/ui/card";
import { pct, usd } from "../lib/format";
import { ciOf, halfWidth, overlaps } from "../lib/stats";
import { SYSTEM_META } from "../lib/systems";
import { SYSTEM_IDS, type DashboardData, type ResultsDoc } from "../lib/types";

interface Kpi {
  key: string;
  label: React.ReactNode;
  value: string | null;
  note: React.ReactNode;
  smoke?: boolean;
  icon: React.ReactNode;
  headline?: boolean;
}

export function KpiCards({ data }: { data: DashboardData }) {
  const docs = SYSTEM_IDS.map((id) => data.systems[id]).filter((d): d is ResultsDoc => !!d);
  const real = docs.filter((d) => !d.is_smoke);
  // KPIs use real results only: a smoke (mock) number is never shown here
  const best = [...real].sort((a, b) => b.metrics.accuracy - a.metrics.accuracy)[0];
  const bestCi = best && ciOf(best);
  const priced = real.filter((d) => d.metrics.cost_per_1k_usd > 0);
  const cheapest = [...priced].sort((a, b) => a.metrics.cost_per_1k_usd - b.metrics.cost_per_1k_usd)[0];
  const isReal = (d?: ResultsDoc): d is ResultsDoc => !!d && !d.is_smoke;
  // the trial-and-reward model once it exists, else the example-taught one
  const trained = [data.systems.grpo_small, data.systems.sft_small].find(isReal);
  const base = isReal(data.systems.base_small) ? data.systems.base_small : undefined;
  const comparable = trained && base;
  const delta = comparable ? trained.metrics.accuracy - base.metrics.accuracy : null;
  const ns = comparable ? overlaps(ciOf(trained), ciOf(base)) : false;

  const kpis: Kpi[] = [
    {
      key: "best",
      label: "Best accuracy",
      value:
        best && bestCi ? `${pct(best.metrics.accuracy)} ± ${(halfWidth(bestCi) * 100).toFixed(1)}` : null,
      note: best ? SYSTEM_META[best.system].name : "No system has results",
      icon: <Trophy aria-hidden className="h-4 w-4" />,
    },
    {
      key: "gain",
      label: "Gain from training",
      value: delta === null ? null : `${delta >= 0 ? "+" : ""}${(delta * 100).toFixed(1)} pts`,
      note:
        delta === null ? (
          "Needs the trained and untrained small model"
        ) : (
          <>
            {trained?.system === "grpo_small" ? "Trial-and-reward" : "Taught-with-examples"} vs untrained
            small model
            {ns ? " · not significant" : ""} (<Term k="ci">95% CI</Term>)
          </>
        ),
      icon: <Gauge aria-hidden className="h-4 w-4" />,
      headline: true,
    },
    {
      key: "cost",
      label: "Cost per 1,000 questions",
      value: cheapest ? usd(cheapest.metrics.cost_per_1k_usd) : null,
      note: cheapest ? `${SYSTEM_META[cheapest.system].name} · assumed GPU price` : "Needs timed GPU runs",
      icon: <Wallet aria-hidden className="h-4 w-4" />,
    },
    {
      key: "size",
      label: "Model size",
      value: "1.5B",
      note: "parameters in the small model, vs 7.6B in the large one",
      icon: <Cpu aria-hidden className="h-4 w-4" />,
    },
  ];

  return (
    <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
      {kpis.map((k, i) => (
        <motion.div
          key={k.key}
          initial={{ opacity: 0, y: 6 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: i * 0.04, duration: 0.25 }}
        >
          {/* gold is reserved for grpo_small and this headline KPI */}
          <Card className={`h-full p-5 ${k.headline ? "border-t-4 border-t-highlight" : ""}`}>
            <div className="flex items-center justify-between gap-2 text-sm text-muted">
              <span className="inline-flex items-center gap-2">
                {k.icon}
                {k.label}
              </span>
              {k.smoke && <SmokeBadge />}
            </div>
            <div className="tabular mt-3 font-display text-3xl font-semibold tracking-tight text-ink">
              {k.value ? (
                <>
                  {k.value.split(" ± ")[0]}
                  {k.value.includes(" ± ") && (
                    <span className="ml-1 font-mono text-base font-normal text-muted">
                      ± {k.value.split(" ± ")[1]}
                    </span>
                  )}
                </>
              ) : (
                <span className="inline-flex items-center rounded-[var(--radius-sm)] border border-dashed border-line px-2 py-0.5 font-sans text-base font-medium text-muted">
                  Not run yet
                </span>
              )}
            </div>
            <div className="mt-1 text-xs leading-5 text-muted">{k.note}</div>
          </Card>
        </motion.div>
      ))}
    </div>
  );
}
