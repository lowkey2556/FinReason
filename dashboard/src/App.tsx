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
import { Glossary } from "./views/Glossary";
import { Term } from "./components/Term";
import { Logo } from "./components/Logo";
import { takeaway } from "./lib/stats";

const NAV = [
  ["accuracy", "Accuracy"],
  ["heatmap", "Topics"],
  ["frontier", "Cost"],
  ["grpo", "Training"],
  ["errors", "Mistakes"],
  ["examples", "Examples"],
  ["dataset", "Dataset"],
  ["glossary", "Glossary"],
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
      <header className="sticky top-0 z-40 border-b border-line bg-page">
        <div className="mx-auto flex max-w-7xl items-center gap-6 px-4 py-3 sm:px-6">
          <a
            href="#top"
            className="flex items-center gap-2 font-display text-lg font-semibold tracking-tight text-ink"
          >
            <Logo />
            FinReason
          </a>
          <nav aria-label="Sections" className="hidden gap-1 md:flex">
            {NAV.map(([id, label]) => (
              <a
                key={id}
                href={`#${id}`}
                className="rounded-[var(--radius-sm)] px-2.5 py-1 font-display text-sm font-medium text-muted border-b-2 border-transparent hover:border-brand hover:text-ink"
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
          <p className="text-sm font-medium text-link">IndiaFinBench evaluation</p>
          <h1 className="mt-1 font-display text-2xl font-semibold tracking-tight text-ink">
            Can a small AI model, trained cheaply, do Indian tax maths as well as one 5× its size?
          </h1>
          <p className="mt-2 max-w-3xl text-sm leading-[22px] text-muted">
            We test language models on 140 held-out questions about <Term k="gst">GST</Term> (Goods and
            Services Tax), <Term k="tds">TDS</Term> (tax deducted at source), income tax, loan{" "}
            <Term k="emi">EMIs</Term>, depreciation, financial ratios, accounting standards and GST return
            checks. Every number below is read from a results file; models without one say "Not run yet".
          </p>
          {!loading && (
            // real results only; never a smoke number
            <p className="mt-4 max-w-3xl rounded-[var(--radius-md)] border border-line border-l-[3px] border-l-highlight bg-card px-4 py-3 text-base text-ink">
              {takeaway(data) ?? "Results pending: training runs in progress."}
            </p>
          )}
        </section>

        <ol className="grid gap-3 sm:grid-cols-3" aria-label="How this works">
          {[
            [
              "Ask",
              "Each model answers 140 Indian tax and finance questions and must end with 'ANSWER: number'.",
            ],
            [
              "Check",
              "Code computes the correct answer from the official rules and marks each reply right or wrong.",
            ],
            ["Compare", "We compare accuracy, the kinds of mistakes, and what each model costs to run."],
          ].map(([t, d], i) => (
            <li
              key={t}
              className="flex gap-3 rounded-[var(--radius-lg)] border border-line bg-card px-4 py-3"
            >
              <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-sunken font-display text-sm font-semibold text-link">
                {i + 1}
              </span>
              <span>
                <span className="block font-display text-sm font-semibold text-ink">{t}</span>
                <span className="block text-sm leading-5 text-muted">{d}</span>
              </span>
            </li>
          ))}
        </ol>

        {anySmoke && (
          <div
            role="status"
            className="flex items-start gap-3 rounded-[var(--radius-lg)] border border-line border-l-[3px] border-l-highlight bg-card px-5 py-3 text-ink"
          >
            <FlaskConical aria-hidden className="mt-0.5 h-5 w-5 shrink-0 text-highlight-ink" />
            <div className="text-sm leading-5">
              <p className="font-medium">{SMOKE_LABEL}</p>
              <p>
                Parts of this page marked "Smoke test" come from a pipeline test with a fake model. They are
                not real results and disappear as real runs arrive.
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
            <Glossary />
          </>
        )}
      </main>
      <footer className="mx-auto max-w-7xl px-4 pb-10 text-xs text-muted sm:px-6">
        FinReason · MIT license · Results schema v1.0
      </footer>
    </div>
  );
}
