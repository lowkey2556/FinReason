import { CartesianGrid, Legend, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { NotRunYet, SmokeBadge, TooltipBox } from "../components/common";
import { axisProps } from "../lib/chart";
import { Card, CardBody, CardHeader } from "../components/ui/card";
import { pct } from "../lib/format";
import type { CurvesDoc } from "../lib/types";

const REWARD_SERIES = [
  { key: "reward", label: "Total reward", color: "var(--series-1)" },
  { key: "rewards/correctness_reward/mean", label: "Correctness", color: "var(--series-2)" },
  { key: "rewards/format_reward/mean", label: "Format", color: "var(--series-3)" },
] as const;

const PROBE_SERIES = [
  { key: "answer_entropy", label: "Answer entropy", color: "var(--series-1)" },
  { key: "constant_answer_frac", label: "Constant-answer share", color: "var(--series-2)" },
  { key: "val_accuracy", label: "Probe accuracy", color: "var(--series-3)" },
] as const;

function MiniLines({
  title,
  rows,
  series,
  percent,
}: {
  title: string;
  rows: Record<string, number | undefined>[];
  series: readonly { key: string; label: string; color: string }[];
  percent?: boolean;
}) {
  const fmt = (v: number) => (percent ? pct(v, 0) : v.toFixed(2));
  return (
    <div>
      <h3 className="mb-2 font-display text-sm font-medium text-ink">{title}</h3>
      <div className="h-60">
        <ResponsiveContainer>
          <LineChart data={rows} margin={{ left: 0, right: 96, top: 8, bottom: 0 }}>
            <CartesianGrid stroke="var(--gridline)" vertical={false} />
            <XAxis dataKey="step" type="number" domain={["dataMin", "dataMax"]} {...axisProps} />
            <YAxis tickFormatter={fmt} width={44} {...axisProps} />
            <Tooltip
              content={({ active, payload, label }) =>
                active && payload?.length ? (
                  <TooltipBox
                    title={`Step ${String(label)}`}
                    rows={payload.map((p) => [String(p.name), fmt(Number(p.value))])}
                  />
                ) : null
              }
            />
            <Legend
              iconType="plainline"
              wrapperStyle={{ fontSize: 12 }}
              formatter={(v) => <span style={{ color: "var(--ink-muted)" }}>{v}</span>}
            />
            {series.map((s) => (
              <Line
                key={s.key}
                dataKey={s.key}
                name={s.label}
                stroke={s.color}
                strokeWidth={2}
                dot={rows.length < 30 ? { r: 3 } : false}
                isAnimationActive={false}
                connectNulls
                label={(props: { index?: number; x?: number | string; y?: number | string }) => {
                  // direct label at the series' last point, so identity is never colour alone
                  const last = rows.findLastIndex((r) => r[s.key] !== undefined && r[s.key] !== null);
                  return props.index === last ? (
                    <text
                      key={s.key}
                      x={Number(props.x) + 6}
                      y={Number(props.y)}
                      dy={4}
                      fontSize={12}
                      fill="var(--ink)"
                    >
                      {s.label}
                    </text>
                  ) : (
                    <g key={`${s.key}-${props.index}`} />
                  );
                }}
              />
            ))}
          </LineChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}

export function GrpoCurves({ curves }: { curves: CurvesDoc | null }) {
  const last = curves?.probes.at(-1);
  return (
    <Card className="min-w-0">
      <CardHeader
        id="grpo"
        title="How training by trial and reward went"
        subtitle="GRPO training curves: reward per step, plus checks for reward hacking on held-out questions (falling answer entropy or a rising constant-answer share means the model is gaming the reward)."
        actions={curves?.is_smoke ? <SmokeBadge /> : undefined}
      />
      <CardBody>
        {!curves || curves.steps.length === 0 ? (
          <NotRunYet what="Notebook 03 writes grpo_curves.json." />
        ) : (
          <>
            <div className="grid gap-6 lg:grid-cols-2">
              <MiniLines title="Rewards" rows={curves.steps} series={REWARD_SERIES} />
              <MiniLines
                title="Collapse probes"
                rows={curves.probes as unknown as Record<string, number>[]}
                series={PROBE_SERIES}
                percent
              />
            </div>
            {last && (
              <details className="mt-5 rounded-[var(--radius-md)] border border-line">
                <summary className="cursor-pointer px-4 py-2 text-sm font-medium text-ink">
                  Sampled completions at step {last.step} ({last.samples.length})
                </summary>
                <div className="divide-y divide-[var(--border)]">
                  {last.samples.map((s) => (
                    <div key={s.id} className="px-4 py-3 text-xs">
                      <div className="mb-1 flex gap-3 font-mono text-muted">
                        <span>{s.id}</span>
                        <span>pred {s.pred ?? "none"}</span>
                        <span>gold {s.gold}</span>
                        <span className={s.correct ? "text-good" : "text-critical"}>
                          {s.correct ? "✓ Correct" : "✗ Wrong"}
                        </span>
                      </div>
                      <pre className="max-h-40 overflow-auto whitespace-pre-wrap text-ink">
                        {s.completion}
                      </pre>
                    </div>
                  ))}
                </div>
              </details>
            )}
          </>
        )}
      </CardBody>
    </Card>
  );
}
