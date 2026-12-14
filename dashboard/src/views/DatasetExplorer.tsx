import { ExternalLink, Search } from "lucide-react";
import { useMemo, useState } from "react";
import { Badge } from "../components/ui/badge";
import { Card, CardBody, CardHeader } from "../components/ui/card";
import { Select } from "../components/ui/select";
import { formatAnswer } from "../lib/format";
import { CATEGORY_LABELS } from "../lib/systems";
import type { DashboardData, Item } from "../lib/types";

const SPLITS = ["train", "val", "test", "handcrafted"] as const;

export function DatasetExplorer({ data }: { data: DashboardData }) {
  const [split, setSplit] = useState("all");
  const [category, setCategory] = useState("all");
  const [difficulty, setDifficulty] = useState("all");
  const [query, setQuery] = useState("");
  const [selected, setSelected] = useState<string | null>(null);

  const counts = useMemo(() => {
    const c: Record<string, Record<string, number>> = {};
    for (const it of data.items) {
      const row = (c[it.category] ??= {});
      row[it.split ?? "?"] = (row[it.split ?? "?"] ?? 0) + 1;
    }
    return c;
  }, [data.items]);

  const q = query.trim().toLowerCase();
  const filtered = data.items.filter(
    (it) =>
      (split === "all" || it.split === split) &&
      (category === "all" || it.category === category) &&
      (difficulty === "all" || it.difficulty === difficulty) &&
      (!q || `${it.id} ${it.question} ${it.context}`.toLowerCase().includes(q)),
  );
  const current: Item | undefined = filtered.find((i) => i.id === selected) ?? filtered[0];

  return (
    <Card>
      <CardHeader
        id="dataset"
        title="IndiaFinBench explorer"
        subtitle="440 questions with programmatic gold answers. Rules are frozen for FY 2025-26 and GST rates from 22 Sep 2025, each citing its official source."
      />
      <CardBody className="space-y-5">
        <div className="overflow-x-auto">
          <table className="w-full text-[12px]">
            <caption className="sr-only">Items per category and split</caption>
            <thead>
              <tr className="border-b border-line text-left text-muted">
                <th className="py-1.5 pr-4 font-medium" scope="col">
                  Category
                </th>
                {SPLITS.map((s) => (
                  <th key={s} className="py-1.5 pr-4 text-right font-medium" scope="col">
                    {s}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody className="font-mono tabular">
              {Object.entries(CATEGORY_LABELS).map(([cat, label]) => (
                <tr key={cat} className="border-b border-line last:border-0">
                  <th scope="row" className="py-1.5 pr-4 text-left font-sans font-normal text-ink">
                    {label}
                  </th>
                  {SPLITS.map((s) => (
                    <td key={s} className="py-1.5 pr-4 text-right text-ink">
                      {counts[cat]?.[s] ?? 0}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <label className="relative">
            <span className="sr-only">Search questions</span>
            <Search aria-hidden className="absolute top-2 left-2.5 h-4 w-4 text-muted" />
            <input
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search"
              className="h-8 w-48 rounded-[var(--radius-sm)] border border-line bg-card pr-3 pl-8 text-[13px] text-ink placeholder:text-muted"
            />
          </label>
          <Select
            label="Split"
            value={split}
            onChange={setSplit}
            options={[{ value: "all", label: "All" }, ...SPLITS.map((s) => ({ value: s, label: s }))]}
          />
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
            label="Difficulty"
            value={difficulty}
            onChange={setDifficulty}
            options={["all", "easy", "med", "hard"].map((d) => ({
              value: d,
              label: d === "all" ? "All" : d,
            }))}
          />
          <span className="text-[12px] text-muted">{filtered.length} items</span>
        </div>

        <div className="grid gap-4 lg:grid-cols-[minmax(0,320px)_minmax(0,1fr)]">
          <ul className="max-h-[480px] overflow-auto rounded-[var(--radius-md)] border border-line">
            {filtered.slice(0, 80).map((it) => (
              <li key={it.id}>
                <button
                  type="button"
                  onClick={() => setSelected(it.id)}
                  aria-current={current?.id === it.id}
                  className={`block w-full border-b border-line px-3 py-2 text-left text-[12px] last:border-0 ${current?.id === it.id ? "bg-brand-tint" : "hover:bg-sunken"}`}
                >
                  <span className="block font-mono text-[11px] text-muted">
                    {it.id} · {it.split}
                  </span>
                  <span className="line-clamp-2 text-ink">{it.question}</span>
                </button>
              </li>
            ))}
          </ul>
          {current && (
            <div className="min-w-0 space-y-3">
              <div className="flex flex-wrap gap-2">
                <Badge tone="brand">{CATEGORY_LABELS[current.category]}</Badge>
                <Badge>{current.difficulty}</Badge>
                <Badge>{current.split}</Badge>
                <Badge>{current.template}</Badge>
              </div>
              <p className="text-[15px] font-medium text-ink">{current.question}</p>
              <pre className="max-h-64 overflow-auto rounded-[var(--radius-md)] bg-sunken p-3 text-[12px] leading-5 whitespace-pre-wrap text-ink">
                {current.context}
              </pre>
              <dl className="grid grid-cols-[auto_1fr] gap-x-4 gap-y-1 text-[12px]">
                <dt className="text-muted">Gold answer</dt>
                <dd className="font-mono font-semibold text-ink">
                  {formatAnswer(current.gold_answer, current.unit)}
                </dd>
                <dt className="text-muted">Tolerance</dt>
                <dd className="font-mono text-ink">±{(current.tolerance * 100).toFixed(1)}% relative</dd>
                <dt className="text-muted">Rule version</dt>
                <dd className="font-mono text-ink">{current.rule_version}</dd>
                <dt className="text-muted">Rule source</dt>
                <dd className="min-w-0 text-ink">
                  {current.source_url ? (
                    <a
                      className="inline-flex items-center gap-1 break-all text-brand underline-offset-2 hover:underline"
                      href={current.source_url}
                      target="_blank"
                      rel="noreferrer"
                    >
                      {new URL(current.source_url).hostname}
                      <ExternalLink aria-hidden className="h-3 w-3" />
                    </a>
                  ) : (
                    <span className="text-muted">Pure formula, no tax rule</span>
                  )}
                </dd>
              </dl>
              {current.solution && (
                <div>
                  <h3 className="mb-1 text-[13px] font-medium text-ink">Worked solution</h3>
                  <ol className="list-decimal space-y-1 pl-5 text-[13px] text-ink">
                    {current.solution.map((s, i) => (
                      <li key={i}>{s}</li>
                    ))}
                  </ol>
                </div>
              )}
            </div>
          )}
        </div>
      </CardBody>
    </Card>
  );
}
