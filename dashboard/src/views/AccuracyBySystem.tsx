import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  LabelList,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { NotRunYet, SystemName, TooltipBox } from "../components/common";
import { axisProps } from "../lib/chart";
import { Card, CardBody, CardHeader } from "../components/ui/card";
import { pct } from "../lib/format";
import { SYSTEM_META } from "../lib/systems";
import { SYSTEM_IDS, type DashboardData, type SystemId } from "../lib/types";

interface Row {
  id: SystemId;
  name: string;
  accuracy: number;
  format: number;
  n: number;
  smoke: boolean;
}

export function AccuracyBySystem({ data }: { data: DashboardData }) {
  const rows: Row[] = SYSTEM_IDS.flatMap((id) => {
    const d = data.systems[id];
    return d
      ? [
          {
            id,
            name: SYSTEM_META[id].label + (d.is_smoke ? " (smoke)" : ""),
            accuracy: d.metrics.accuracy,
            format: d.metrics.format_valid_rate,
            n: d.metrics.n,
            smoke: d.is_smoke,
          },
        ]
      : [];
  });
  const missing = SYSTEM_IDS.filter((id) => !data.systems[id]);

  return (
    <Card>
      <CardHeader
        id="accuracy"
        title="Accuracy by system"
        subtitle="Share of the 140 eval questions answered within tolerance, with a valid ANSWER line."
      />
      <CardBody>
        {rows.length === 0 ? (
          <NotRunYet what="Run a notebook or drop a results JSON to see accuracy." />
        ) : (
          <div style={{ height: rows.length * 44 + 40 }}>
            <ResponsiveContainer>
              <BarChart data={rows} layout="vertical" margin={{ left: 8, right: 56, top: 4, bottom: 4 }}>
                <CartesianGrid horizontal={false} stroke="var(--gridline)" />
                <XAxis
                  type="number"
                  domain={[0, 1]}
                  tickFormatter={(v: number) => pct(v, 0)}
                  {...axisProps}
                />
                <YAxis type="category" dataKey="name" width={170} {...axisProps} />
                <Tooltip
                  cursor={{ fill: "var(--surface-sunken)" }}
                  content={({ active, payload }) => {
                    const r = active && (payload?.[0]?.payload as Row | undefined);
                    return r ? (
                      <TooltipBox
                        title={r.name}
                        rows={[
                          ["Accuracy", pct(r.accuracy)],
                          ["Format valid", pct(r.format)],
                          ["Questions", String(r.n)],
                        ]}
                      />
                    ) : null;
                  }}
                />
                <Bar dataKey="accuracy" radius={[0, 4, 4, 0]} barSize={22} isAnimationActive={false}>
                  {rows.map((r) => (
                    <Cell
                      key={r.id}
                      fill={SYSTEM_META[r.id].color}
                      fillOpacity={r.smoke ? 0.45 : 1}
                      stroke={SYSTEM_META[r.id].color}
                      strokeDasharray={r.smoke ? "3 2" : undefined}
                    />
                  ))}
                  <LabelList
                    dataKey="accuracy"
                    position="right"
                    formatter={(v) => pct(Number(v))}
                    style={{ fill: "var(--ink)", fontSize: 12, fontFamily: "var(--font-mono)" }}
                  />
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        )}
        {missing.length > 0 && (
          <div className="mt-3 flex flex-wrap items-center gap-x-4 gap-y-1 text-[12px] text-muted">
            <span>Not run yet:</span>
            {missing.map((id) => (
              <SystemName key={id} id={id} />
            ))}
          </div>
        )}
      </CardBody>
    </Card>
  );
}
