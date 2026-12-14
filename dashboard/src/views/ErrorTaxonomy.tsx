import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { NotRunYet, TooltipBox } from "../components/common";
import { axisProps } from "../lib/chart";
import { Card, CardBody, CardHeader } from "../components/ui/card";
import { ERROR_META, ERROR_TYPES, SYSTEM_META } from "../lib/systems";
import { SYSTEM_IDS, type DashboardData } from "../lib/types";

export function ErrorTaxonomy({ data }: { data: DashboardData }) {
  const rows = SYSTEM_IDS.flatMap((id) => {
    const d = data.systems[id];
    if (!d) return [];
    return [{ name: SYSTEM_META[id].label + (d.is_smoke ? " (smoke)" : ""), ...d.metrics.error_taxonomy }];
  });
  return (
    <Card>
      <CardHeader
        id="errors"
        title="Error taxonomy"
        subtitle="Wrong answers per system, auto-tagged: extraction, formula or rule, arithmetic slip, format, or no answer."
      />
      <CardBody>
        {rows.length === 0 ? (
          <NotRunYet />
        ) : (
          <div style={{ height: rows.length * 44 + 80 }}>
            <ResponsiveContainer>
              <BarChart data={rows} layout="vertical" margin={{ left: 8, right: 24 }}>
                <CartesianGrid horizontal={false} stroke="var(--gridline)" />
                <XAxis type="number" allowDecimals={false} {...axisProps} />
                <YAxis type="category" dataKey="name" width={170} {...axisProps} />
                <Tooltip
                  cursor={{ fill: "var(--surface-sunken)" }}
                  content={({ active, payload, label }) =>
                    active && payload?.length ? (
                      <TooltipBox
                        title={String(label)}
                        rows={payload.map((p) => [String(p.name), String(p.value)])}
                      />
                    ) : null
                  }
                />
                <Legend
                  wrapperStyle={{ fontSize: 12 }}
                  formatter={(v) => <span style={{ color: "var(--ink-muted)" }}>{v}</span>}
                />
                {ERROR_TYPES.map((e, i) => (
                  <Bar
                    key={e}
                    dataKey={e}
                    name={ERROR_META[e].label}
                    stackId="err"
                    fill={ERROR_META[e].color}
                    stroke="var(--surface-card)"
                    strokeWidth={2}
                    radius={i === ERROR_TYPES.length - 1 ? [0, 4, 4, 0] : undefined}
                    barSize={22}
                    isAnimationActive={false}
                  />
                ))}
              </BarChart>
            </ResponsiveContainer>
          </div>
        )}
      </CardBody>
    </Card>
  );
}
