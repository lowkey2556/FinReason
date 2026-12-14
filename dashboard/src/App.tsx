import { FlaskConical, FolderGit2 } from "lucide-react";
import { useEffect, useState } from "react";
import { DropZone } from "./components/DropZone";
import { ThemeToggle } from "./components/ThemeToggle";
import { loadAll, readDropped, SMOKE_LABEL } from "./lib/loader";
import { SYSTEM_IDS, type DashboardData } from "./lib/types";
import { AccuracyBySystem } from "./views/AccuracyBySystem";
import { CategoryHeatmap } from "./views/CategoryHeatmap";
import { DatasetExplorer } from "./views/DatasetExplorer";
import { EfficiencyFrontier } from "./views/EfficiencyFrontier";
import { ErrorTaxonomy } from "./views/ErrorTaxonomy";
import { ExampleBrowser } from "./views/ExampleBrowser";
import { GrpoCurves } from "./views/GrpoCurves";
import { KpiCards } from "./views/KpiCards";

const NAV = [
  ["accuracy", "Accuracy"],
  ["heatmap", "Categories"],
  ["frontier", "Efficiency"],
  ["grpo", "GRPO"],
  ["errors", "Errors"],
  ["examples", "Examples"],
  ["dataset", "Dataset"],
] as const;

const REPO_URL = "https://github.com/lowkey2556/FinReason";

export default function App() {
  const [data, setData] = useState<DashboardData>({ systems: {}, curves: null, items: [] });
  const [messages, setMessages] = useState<string[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadAll(import.meta.env.BASE_URL)
      .then(({ data, errors }) => {
        setData(data);
        setMessages(errors);
      })
      .catch((e: unknown) => setMessages([e instanceof Error ? e.message : String(e)]))
      .finally(() => setLoading(false));
  }, []);

  const onFiles = async (files: File[]) => {
    const r = await readDropped(files, data);
    setData(r.data);
    setMessages([...(r.added ? [`Loaded ${r.added} file(s).`] : []), ...r.errors]);
  };

  const anySmoke = SYSTEM_IDS.some((id) => data.systems[id]?.is_smoke) || data.curves?.is_smoke;

  return (
    <div className="min-h-screen">
      <header className="sticky top-0 z-40 border-b border-line bg-[color-mix(in_oklab,var(--surface-page)_88%,transparent)] backdrop-blur">
        <div className="mx-auto flex max-w-7xl items-center gap-6 px-4 py-3 sm:px-6">
          <a
            href="#top"
            className="flex items-center gap-2 font-display text-lg font-semibold tracking-tight text-ink"
          >
            <span aria-hidden className="h-4 w-4 rounded-[4px] bg-accent" />
            FinReason
          </a>
          <nav aria-label="Sections" className="hidden gap-1 md:flex">
            {NAV.map(([id, label]) => (
              <a
                key={id}
                href={`#${id}`}
                className="rounded-[var(--radius-sm)] px-2.5 py-1 font-display text-sm font-medium text-muted hover:bg-sunken hover:text-ink"
              >
                {label}
              </a>
            ))}
          </nav>
          <div className="ml-auto flex items-center gap-1">
            <a
              href={REPO_URL}
              className="rounded-[var(--radius-md)] p-2 text-muted hover:bg-sunken hover:text-ink"
              aria-label="GitHub repository"
            >
              <FolderGit2 className="h-4 w-4" />
            </a>
            <ThemeToggle />
          </div>
        </div>
      </header>

      <main id="top" className="mx-auto max-w-7xl space-y-6 px-4 py-8 sm:px-6">
        <section>
          <p className="text-sm font-medium text-accent">IndiaFinBench evaluation</p>
          <h1 className="mt-1 font-display text-2xl font-semibold tracking-tight text-ink">
            Can a post-trained 1.5B model match a 7B model, or a calculator agent, on Indian tax math?
          </h1>
          <p className="mt-2 max-w-3xl text-sm leading-[22px] text-muted">
            Six systems on 140 held-out questions covering GST, TDS, income tax, EMI, depreciation, ratios,
            Ind AS and GSTR reconciliation. Every number below is read from a results file; systems without
            one say so.
          </p>
        </section>

        {anySmoke && (
          <div
            role="status"
            className="flex items-start gap-3 rounded-[var(--radius-lg)] bg-smoke-bg px-5 py-3 text-smoke-ink"
          >
            <FlaskConical aria-hidden className="mt-0.5 h-5 w-5 shrink-0" />
            <div className="text-sm leading-5">
              <p className="font-medium">{SMOKE_LABEL}</p>
              <p>
                Some systems below only have CPU smoke-test output from a mock model. They are marked SMOKE
                and drawn faded.
              </p>
            </div>
          </div>
        )}

        <DropZone onFiles={onFiles} />
        {messages.length > 0 && (
          <ul className="space-y-1 text-xs text-muted" aria-live="polite">
            {messages.map((m) => (
              <li key={m}>{m}</li>
            ))}
          </ul>
        )}

        {loading ? (
          <p className="py-20 text-center text-sm text-muted">Loading results…</p>
        ) : (
          <>
            <KpiCards data={data} />
            <div className="grid gap-6 xl:grid-cols-2">
              <AccuracyBySystem data={data} />
              <CategoryHeatmap data={data} />
            </div>
            <div className="grid gap-6 xl:grid-cols-2">
              <EfficiencyFrontier data={data} />
              <ErrorTaxonomy data={data} />
            </div>
            <GrpoCurves curves={data.curves} />
            <ExampleBrowser data={data} />
            <DatasetExplorer data={data} />
          </>
        )}
      </main>
      <footer className="mx-auto max-w-7xl px-4 pb-10 text-xs text-muted sm:px-6">
        FinReason · MIT license · Results schema v1.0
      </footer>
    </div>
  );
}
