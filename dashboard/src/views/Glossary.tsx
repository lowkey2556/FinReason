import { useState } from "react";
import { Card, CardBody, CardHeader } from "../components/ui/card";
import { GLOSSARY } from "../glossary";

export function Glossary() {
  const [q, setQ] = useState("");
  const s = q.trim().toLowerCase();
  const entries = Object.entries(GLOSSARY).filter(([, g]) =>
    !s ? true : [g.term, g.long ?? "", g.plain].some((t) => t.toLowerCase().includes(s)),
  );
  return (
    <Card>
      <CardHeader
        id="glossary"
        title="Glossary"
        subtitle="Every finance and machine-learning term used on this page, in one plain sentence."
        actions={
          <label className="text-sm">
            <span className="sr-only">Search the glossary</span>
            <input
              type="search"
              value={q}
              onChange={(e) => setQ(e.target.value)}
              placeholder="Search terms"
              className="w-56 rounded-[var(--radius-md)] border border-line bg-card px-3 py-1.5 text-sm text-ink placeholder:text-muted"
            />
          </label>
        }
      />
      <CardBody>
        {(["finance", "ml"] as const).map((kind) => {
          const list = entries.filter(([, g]) => g.kind === kind);
          if (!list.length) return null;
          return (
            <section key={kind} className="mb-5 last:mb-0">
              <h3 className="mb-2 font-display text-sm font-medium text-muted">
                {kind === "finance" ? "Finance and tax" : "Machine learning"}
              </h3>
              <dl className="grid gap-3 md:grid-cols-2">
                {list.map(([k, g]) => (
                  <div key={k} className="rounded-[var(--radius-md)] bg-sunken px-4 py-3">
                    <dt className="text-sm font-medium text-ink">
                      {g.term}
                      {g.long && <span className="font-normal text-muted"> · {g.long}</span>}
                    </dt>
                    <dd className="mt-1 text-sm leading-5 text-ink">{g.plain}</dd>
                    {g.example && <dd className="mt-1 text-xs text-muted">e.g. {g.example}</dd>}
                  </div>
                ))}
              </dl>
            </section>
          );
        })}
        {entries.length === 0 && <p className="text-sm text-muted">No terms match "{q}".</p>}
      </CardBody>
    </Card>
  );
}
