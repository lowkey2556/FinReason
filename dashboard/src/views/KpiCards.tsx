import { motion } from "framer-motion";
import { Database, Gauge, Trophy, Wallet } from "lucide-react";
import { SmokeBadge } from "../components/common";
import { Card } from "../components/ui/card";
import { pct, usd } from "../lib/format";
import { SYSTEM_META } from "../lib/systems";
import { SYSTEM_IDS, type DashboardData, type ResultsDoc } from "../lib/types";

interface Kpi {
  label: string;
  value: string | null;
  note: string;
  smoke?: boolean;
  icon: React.ReactNode;
}

export function KpiCards({ data }: { data: DashboardData }) {
  const docs = SYSTEM_IDS.map((id) => data.systems[id]).filter((d): d is ResultsDoc => !!d);
  const real = docs.filter((d) => !d.is_smoke);
  const pool = real.length ? real : docs;
  const best = [...pool].sort((a, b) => b.metrics.accuracy - a.metrics.accuracy)[0];
  const priced = real.filter((d) => d.metrics.cost_per_1k_usd > 0);
  const cheapest = [...priced].sort((a, b) => a.metrics.cost_per_1k_usd - b.metrics.cost_per_1k_usd)[0];
  const grpo = data.systems.grpo_small;
  const base = data.systems.base_small;
  const delta =
    grpo && base && grpo.is_smoke === base.is_smoke ? grpo.metrics.accuracy - base.metrics.accuracy : null;
  const evalItems = data.items.filter((i) => i.split === "test" || i.split === "handcrafted").length;

  const kpis: Kpi[] = [
    {
      label: "Best accuracy",
      value: best ? pct(best.metrics.accuracy) : null,
      note: best ? SYSTEM_META[best.system].label : "No system has results",
      smoke: best?.is_smoke,
      icon: <Trophy aria-hidden className="h-4 w-4" />,
    },
    {
      label: "GRPO vs base_small",
      value: delta === null ? null : `${delta >= 0 ? "+" : ""}${(delta * 100).toFixed(1)} pts`,
      note: delta === null ? "Needs both systems" : "Accuracy change on the eval set",
      smoke: grpo?.is_smoke,
      icon: <Gauge aria-hidden className="h-4 w-4" />,
    },
    {
      label: "Cheapest per 1k questions",
      value: cheapest ? usd(cheapest.metrics.cost_per_1k_usd) : null,
      note: cheapest ? `${SYSTEM_META[cheapest.system].label} · assumed GPU price` : "Needs timed GPU runs",
      icon: <Wallet aria-hidden className="h-4 w-4" />,
    },
    {
      label: "IndiaFinBench",
      value: data.items.length ? String(data.items.length) : null,
      note: `${evalItems} eval items · ${real.length}/${SYSTEM_IDS.length} systems with real results`,
      icon: <Database aria-hidden className="h-4 w-4" />,
    },
  ];

  return (
    <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
      {kpis.map((k, i) => (
        <motion.div
          key={k.label}
          initial={{ opacity: 0, y: 6 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: i * 0.04, duration: 0.25 }}
        >
          {/* gold is reserved for grpo_small and this headline KPI */}
          <Card
            className={`h-full p-5 ${k.label === "GRPO vs base_small" ? "border-t-4 border-t-highlight" : ""}`}
          >
            <div className="flex items-center justify-between text-sm text-muted">
              <span className="inline-flex items-center gap-2">
                {k.icon}
                {k.label}
              </span>
              {k.smoke && <SmokeBadge />}
            </div>
            <div className="mt-3 font-display text-3xl font-semibold tracking-tight text-ink tabular">
              {k.value ?? <span className="font-sans text-lg font-medium text-muted">Not run yet</span>}
            </div>
            <div className="mt-1 truncate text-xs text-muted">{k.note}</div>
          </Card>
        </motion.div>
      ))}
    </div>
  );
}
