/** Recessive axis styling shared by every Recharts chart. */
export const axisProps = {
  stroke: "var(--ink-muted)",
  tick: { fill: "var(--ink-muted)", fontSize: 12 },
  tickLine: false,
  axisLine: { stroke: "var(--border)" },
} as const;
