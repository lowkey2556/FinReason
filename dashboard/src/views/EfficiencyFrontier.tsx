import { useState } from "react";
import {
  CartesianGrid,
  LabelList,
  ResponsiveContainer,
  Scatter,
  ScatterChart,
  Tooltip,
  XAxis,
  YAxis,
  ZAxis,
} from "recharts";
import { NotRunYet, TooltipBox } from "../components/common";
import { axisProps } from "../lib/chart";
import { Card, CardBody, CardHeader } from "../components/ui/card";
import { Tabs, TabsList, TabsTrigger } from "../components/ui/tabs";
import { pct, secs, usd } from "../lib/format";
import { frontier } from "../lib/frontier";
import { SYSTEM_META } from "../lib/systems";
import { SYSTEM_IDS, type DashboardData, type SystemId } from "../lib/types";

type XKey = "cost" | "latency";
interface Point {
  id: SystemId;
  name: string;
  x: number;
  y: number;
  smoke: boolean;
  tokens: number;
}

export function EfficiencyFrontier({ data }: { data: DashboardData }) {
  const [xKey, setXKey] = useState<XKey>("cost");
  const points: Point[] = SYSTEM_IDS.flatMap((id) => {
    const d = data.systems[id];
    if (!d || d.is_smoke) return [];
    const x = xKey === "cost" ? d.metrics.cost_per_1k_usd : d.metrics.latency_p50_s;
    return [
      {
        id,
        name: SYSTEM_META[id].short,
        x,
        y: d.metrics.accuracy,
        smoke: d.is_smoke,
        tokens: d.metrics.avg_output_tokens,
      },
    ];
  });
  const timed = points.filter((p) => p.x > 0);
  const onFrontier = frontier(timed);
  const fmtX = xKey === "cost" ? usd : secs;

  return (
    <Card className="min-w-0">
      <CardHeader
        id="frontier"
        title="Accuracy for the money"
        subtitle="Efficiency frontier: accuracy vs serving cost or speed. Cost uses an assumed GPU price × measured wall time."
        actions={
          <Tabs value={xKey} onValueChange={(v) => setXKey(v as XKey)}>
            <TabsList aria-label="X axis">
              <TabsTrigger value="cost">Cost / 1k</TabsTrigger>
              <TabsTrigger value="latency">Latency p50</TabsTrigger>
            </TabsList>
          </Tabs>
        }
      />
      <CardBody>
        {timed.length === 0 ? (
          <NotRunYet what="Needs timed GPU runs (smoke runs have no latency or cost)." />
        ) : (
          <div className="h-80">
            <ResponsiveContainer>
              <ScatterChart margin={{ left: 8, right: 32, top: 16, bottom: 8 }}>
                <CartesianGrid stroke="var(--gridline)" />
                <XAxis type="number" dataKey="x" name={xKey} tickFormatter={fmtX} {...axisProps} />
                <YAxis
                  type="number"
                  dataKey="y"
                  domain={[0, 1]}
                  tickFormatter={(v: number) => pct(v, 0)}
                  {...axisProps}
                />
                <ZAxis range={[110, 110]} />
                <Tooltip
                  content={({ active, payload }) => {
                    const p = active && (payload?.[0]?.payload as Point | undefined);
                    return p ? (
                      <TooltipBox
                        title={SYSTEM_META[p.id].name}
                        rows={[
                          ["Accuracy", pct(p.y)],
                          [xKey === "cost" ? "Cost / 1k" : "Latency p50", fmtX(p.x)],
                          ["Avg output tokens", p.tokens.toFixed(0)],
                          ["Frontier", onFrontier.has(p.id) ? "yes" : "no"],
                        ]}
                      />
                    ) : null;
                  }}
                />
                {timed.map((p) => (
                  <Scatter
                    key={p.id}
                    data={[p]}
                    fill={SYSTEM_META[p.id].kind === "base" ? "var(--surface-card)" : SYSTEM_META[p.id].color}
                    stroke={
                      SYSTEM_META[p.id].kind === "base"
                        ? SYSTEM_META[p.id].color
                        : onFrontier.has(p.id)
                          ? "var(--ink)"
                          : "var(--surface-card)"
                    }
                    strokeWidth={2}
                    strokeDasharray={SYSTEM_META[p.id].kind === "base" ? "3 2" : undefined}
                    isAnimationActive={false}
                  >
                    <LabelList
                      dataKey="name"
                      content={(l: {
                        x?: number | string | null;
                        y?: number | string | null;
                        value?: unknown;
                      }) => (
                        // own <text> so recharts does not wrap the name word by word
                        <text
                          x={Number(l.x) + 8}
                          y={Number(l.y) - 6}
                          textAnchor="middle"
                          fontSize={12}
                          fill="var(--ink)"
                        >
                          {String(l.value ?? "")}
                        </text>
                      )}
                    />
                  </Scatter>
                ))}
              </ScatterChart>
            </ResponsiveContainer>
          </div>
        )}
        <p className="mt-3 text-xs text-muted">
          How to read: each dot is a model. Higher means more accurate, further left means cheaper (or
          faster). Up-left is better; ringed dots are the best trade-offs. Hollow dashed dots are base models.
        </p>
      </CardBody>
    </Card>
  );
}
