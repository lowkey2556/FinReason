import { CheckCircle2, Wrench, XCircle } from "lucide-react";
import { useMemo, useState } from "react";
import { NotRunYet, SystemName } from "../components/common";
import { Badge } from "../components/ui/badge";
import { Card, CardBody, CardHeader } from "../components/ui/card";
import { Select } from "../components/ui/select";
import { formatAnswer } from "../lib/format";
import { CATEGORY_LABELS, SYSTEM_META } from "../lib/systems";
import { SYSTEM_IDS, type DashboardData, type Item, type Prediction, type SystemId } from "../lib/types";

const PAGE = 60;

export function ExampleBrowser({ data }: { data: DashboardData }) {
  const systems = SYSTEM_IDS.filter((id) => data.systems[id]);
  const [category, setCategory] = useState("all");
  const [system, setSystem] = useState<string>(systems[0] ?? "");
  const [outcome, setOutcome] = useState("all");
  const [selected, setSelected] = useState<string | null>(null);

  const preds = useMemo(() => {
    const map: Partial<Record<SystemId, Map<string, Prediction>>> = {};
    for (const id of systems) map[id] = new Map(data.systems[id]?.predictions.map((p) => [p.id, p]));
    return map;
  }, [data, systems]);

  const evalItems = data.items.filter((i) => i.split === "test" || i.split === "handcrafted");
  const activeSystem = (systems.includes(system as SystemId) ? system : systems[0]) as SystemId | undefined;
  const filtered = evalItems.filter((it) => {
    if (category !== "all" && it.category !== category) return false;
    if (outcome === "all" || !activeSystem) return true;
    const p = preds[activeSystem]?.get(it.id);
    return p ? (outcome === "correct") === p.correct : false;
  });
  const current: Item | undefined = filtered.find((i) => i.id === selected) ?? filtered[0];

  return (
    <Card>
      <CardHeader
        id="examples"
        title="Example browser"
        subtitle="Every eval question with each system's full output and the gold answer."
        actions={
          <>
            <Select
              label="Category"
              value={category}
              onChange={setCategory}
              options={[
                { value: "all", label: "All" },
                ...Object.entries(CATEGORY_LABELS).map(([v, l]) => ({ value: v, label: l })),
              ]}
            />
            <Select
              label="System"
              value={activeSystem ?? ""}
              onChange={setSystem}
              options={systems.map((id) => ({ value: id, label: SYSTEM_META[id].label }))}
            />
            <Select
              label="Outcome"
              value={outcome}
              onChange={setOutcome}
              options={[
                { value: "all", label: "All" },
                { value: "correct", label: "Correct" },
                { value: "wrong", label: "Wrong" },
              ]}
            />
          </>
        }
      />
      <CardBody>
        {systems.length === 0 ? (
          <NotRunYet />
        ) : (
          <div className="grid gap-4 lg:grid-cols-[minmax(0,320px)_minmax(0,1fr)]">
            <ul
              className="max-h-[560px] overflow-auto rounded-[var(--radius-md)] border border-line"
              aria-label={`${filtered.length} matching questions`}
            >
              {filtered.slice(0, PAGE).map((it) => {
                const p = activeSystem ? preds[activeSystem]?.get(it.id) : undefined;
                const active = current?.id === it.id;
                return (
                  <li key={it.id}>
                    <button
                      type="button"
                      onClick={() => setSelected(it.id)}
                      aria-current={active}
                      className={`flex w-full items-start gap-2 border-b border-line px-3 py-2 text-left text-[12px] last:border-0 ${active ? "bg-brand-tint" : "hover:bg-sunken"}`}
                    >
                      {p?.correct ? (
                        <CheckCircle2 aria-label="correct" className="mt-0.5 h-4 w-4 shrink-0 text-good" />
                      ) : (
                        <XCircle aria-label="wrong" className="mt-0.5 h-4 w-4 shrink-0 text-critical" />
                      )}
                      <span className="min-w-0">
                        <span className="block font-mono text-[11px] text-muted">{it.id}</span>
                        <span className="line-clamp-2 text-ink">{it.question}</span>
                      </span>
                    </button>
                  </li>
                );
              })}
              {filtered.length > PAGE && (
                <li className="px-3 py-2 text-[12px] text-muted">
                  Showing {PAGE} of {filtered.length}; narrow the filters to see more.
                </li>
              )}
              {filtered.length === 0 && (
                <li className="px-3 py-6 text-center text-[12px] text-muted">No matches.</li>
              )}
            </ul>
            {current && <ItemDetail item={current} systems={systems} preds={preds} data={data} />}
          </div>
        )}
      </CardBody>
    </Card>
  );
}

function ItemDetail({
  item,
  systems,
  preds,
  data,
}: {
  item: Item;
  systems: SystemId[];
  preds: Partial<Record<SystemId, Map<string, Prediction>>>;
  data: DashboardData;
}) {
  return (
    <div className="min-w-0 space-y-4">
      <div className="flex flex-wrap items-center gap-2">
        <Badge tone="brand">{CATEGORY_LABELS[item.category] ?? item.category}</Badge>
        <Badge>{item.difficulty}</Badge>
        <span className="font-mono text-[11px] text-muted">{item.id}</span>
      </div>
      <p className="text-[15px] font-medium text-ink">{item.question}</p>
      <pre className="max-h-56 overflow-auto rounded-[var(--radius-md)] bg-sunken p-3 text-[12px] leading-5 whitespace-pre-wrap text-ink">
        {item.context}
      </pre>
      <div className="text-[13px] text-ink">
        Gold answer:{" "}
        <span className="font-mono font-semibold">{formatAnswer(item.gold_answer, item.unit)}</span>
        <span className="text-muted"> (tolerance ±{(item.tolerance * 100).toFixed(1)}%)</span>
      </div>
      <div className="space-y-2">
        {systems.map((id) => {
          const p = preds[id]?.get(item.id);
          return (
            <details
              key={id}
              className="rounded-[var(--radius-md)] border border-line"
              open={systems.length <= 3}
            >
              <summary className="flex cursor-pointer flex-wrap items-center gap-3 px-3 py-2 text-[12px]">
                <SystemName id={id} smoke={data.systems[id]?.is_smoke} />
                {p ? (
                  <>
                    <span className={p.correct ? "text-good" : "text-critical"}>
                      {p.correct ? "✓ correct" : "✗ wrong"}
                    </span>
                    <span className="font-mono text-muted">pred {p.pred ?? "none"}</span>
                    {p.error_type && <Badge>{p.error_type.replaceAll("_", " ")}</Badge>}
                    {p.tool_calls && p.tool_calls.length > 0 && (
                      <Badge>
                        <Wrench aria-hidden className="h-3 w-3" />
                        {p.tool_calls.length} tool calls
                      </Badge>
                    )}
                  </>
                ) : (
                  <span className="text-muted">no prediction</span>
                )}
              </summary>
              {p && (
                <div className="border-t border-line px-3 py-2">
                  {p.tool_calls?.map((t, i) => (
                    <div key={i} className="mb-1 font-mono text-[11px] text-muted">
                      {t.name}({JSON.stringify(t.arguments)}) → {t.result}
                    </div>
                  ))}
                  <pre className="max-h-64 overflow-auto text-[12px] leading-5 whitespace-pre-wrap text-ink">
                    {p.output}
                  </pre>
                </div>
              )}
            </details>
          );
        })}
      </div>
    </div>
  );
}
