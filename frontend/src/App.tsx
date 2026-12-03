import { useEffect, useState } from "react";
import { auditFiling, auditUpload, getEvaluation, getFilings, getHealth } from "./api";
import savedReports from "./demo-data.json";
import benchmarkCase from "./benchmark-case.json";
import { Evidence } from "./Evidence";
import { Scoreboard } from "./Evaluation";
import type { Evaluation, Filing, Report } from "./model";
import { UseCases } from "./UseCases";

const snapshots = { ...savedReports, [benchmarkCase.filing_id]: benchmarkCase } as Record<string, Report>;
const staticDemo = import.meta.env.MODE === "static";
const samples = [
  { id: "sample-mismatch", title: "Synthetic mismatch", detail: "Controlled failure · USD" },
  { id: benchmarkCase.filing_id, title: "NFiniTi · FY 2023", detail: "SEC cash-flow finding · Saved evidence" },
  { id: "replay-aapl-2023", title: "Apple · FY 2023", detail: "SEC balance sheet · Public replay" },
  { id: "replay-msft-2023", title: "Microsoft · FY 2023", detail: "SEC balance sheet · Public replay" },
];
const pages = ["Audit", "Use cases", "Evaluation", "About"] as const;
type Page = typeof pages[number];
const routes: Record<Page, string> = {
  Audit: "#audit",
  "Use cases": "#use-cases",
  Evaluation: "#evaluation",
  About: "#about",
};

function currentPage(): Page {
  return pages.find((item) => routes[item] === window.location.hash) ?? "Audit";
}

function currentSample(): string {
  const requested = new URLSearchParams(window.location.search).get("case");
  return samples.find((sample) => sample.id === requested)?.id ?? samples[0].id;
}

export function App() {
  const [page, setPage] = useState(currentPage);
  const [selection, setSelection] = useState(currentSample);
  const [report, setReport] = useState<Report>(() => snapshots[currentSample()]);
  const [filings, setFilings] = useState<Filing[]>([]);
  const [paid, setPaid] = useState(false);
  const [connected, setConnected] = useState(false);
  const [evaluation, setEvaluation] = useState<Evaluation | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (staticDemo) return;
    getFilings().then(({ items }) => { setFilings(items); setConnected(true); }).catch(() => {});
    getEvaluation().then(setEvaluation).catch(() => {});
    getHealth().then((status) => setPaid(status.paid_explainer_enabled)).catch(() => {});
  }, []);

  useEffect(() => {
    const navigate = () => {
      setPage(currentPage());
      window.scrollTo(0, 0);
    };
    window.addEventListener("hashchange", navigate);
    return () => window.removeEventListener("hashchange", navigate);
  }, []);

  const options = [
    ...samples,
    ...filings.filter((filing) => !snapshots[filing.filing_id]).map((filing) => ({
      id: filing.filing_id,
      title: filing.ticker ? `${filing.ticker} · ${filing.form ?? filing.kind}` : filing.filing_id,
      detail: filing.period_end ?? filing.kind,
    })),
  ];

  const canRunSelected = connected && filings.some((entry) => entry.filing_id === selection);
  const reportTitle = options.find((option) => option.id === report.filing_id)?.title;

  function select(id: string) {
    setSelection(id);
    setError("");
    if (snapshots[id]) {
      setReport(snapshots[id]);
      const url = new URL(window.location.href);
      url.searchParams.set("case", id);
      window.history.replaceState(null, "", url);
    }
  }

  async function run(file?: File, explain = false) {
    setError("");
    if (file && file.size > 50 * 1024 * 1024) {
      setError("The maximum upload size is 50 MiB.");
      return;
    }
    if (!file && !canRunSelected && snapshots[selection]) {
      setReport(snapshots[selection]);
      return;
    }
    setBusy(true);
    try {
      const result = file ? await auditUpload(file) : await auditFiling(explain ? report.filing_id : selection, explain);
      setReport(result);
      if (file) setSelection(result.filing_id);
      if (file) {
        const { items } = await getFilings();
        setFilings(items);
      }
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "The audit could not be completed.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="workspace">
      <aside className="rail">
        <div className="brand"><span className="mark" aria-hidden="true">H</span><span>Herculean <b>Audit</b></span></div>
        <nav aria-label="Workspace navigation">
          {pages.map((item) => (
            <button key={item} aria-current={item === page ? "page" : undefined}
              onClick={() => { window.location.hash = routes[item]; }}>{item}</button>
          ))}
        </nav>
        <a className="project-link" href="https://github.com/iferdous/Herculean">Source on GitHub</a>
      </aside>
      <main>
        {page === "Audit" && (
          <>
            <header className="page-header">
              <h1>Filing audit</h1>
              <p className="intro">Trace a reported total to the facts and rounding bounds behind it.</p>
            </header>
            <div className="audit-grid">
              <section className="case-panel" aria-label="Audit inputs">
                <h2>Case files</h2>
                <fieldset disabled={busy}>
                  <legend className="sr-only">Choose a filing</legend>
                  {options.map((option) => (
                    <label key={option.id} className="case-option">
                      <input type="radio" name="filing" value={option.id} checked={selection === option.id}
                        onChange={() => select(option.id)} />
                      <span><b>{option.title}</b><small>{option.detail}</small></span>
                    </label>
                  ))}
                </fieldset>
                <button className="primary" type="button" disabled={busy} onClick={() => void run()}>
                  {busy ? "Auditing…" : canRunSelected ? "Run audit" : "View saved audit"}
                </button>
                {!staticDemo && <div className="upload">
                  <label htmlFor="file">Audit your own filing</label>
                  <input id="file" type="file" accept=".xml,.zip" disabled={busy || !connected}
                    onChange={(event) => {
                      const file = event.currentTarget.files?.[0];
                      event.currentTarget.value = "";
                      if (file) void run(file);
                    }} />
                  <small>{connected ? "Extracted XML or flat ZIP. Uploads stay in the local store."
                    : "Start the local API to run uploads."}</small>
                </div>}
                <div aria-live="polite">{busy && <p className="provenance">Reading facts and running checks.</p>}</div>
                {error && <p role="alert" className="error">{error}</p>}
              </section>
              <Evidence report={report} title={reportTitle}
                explain={paid && !busy && report.run_id &&
                  ["synthetic", "public-replay", "edgar"].includes(report.source_kind)
                  ? () => void run(undefined, true) : undefined} />
            </div>
          </>
        )}
        {page === "Use cases" && <UseCases />}
        {page === "Evaluation" && <Scoreboard evaluation={evaluation} />}
        {page === "About" && (
          <section className="document-panel">
            <h1>About the audit</h1>
            <p className="intro">A reproducible check on the figures machines read from SEC filings.</p>
            <h2>How it works</h2>
            <p>The parser reads tagged values, their reporting context, and units. The calculation engine checks signed sums in matching contexts and compares decimal intervals that account for rounding.</p>
            <h2>Who can use it</h2>
            <p>A reporting team can triage possible tagging or arithmetic inconsistencies. A data engineering team can route suspicious filings for review before exposing numbers downstream.</p>
            <h2>Sources</h2>
            <ul>
              <li><a href="https://www.sec.gov/search-filings/edgar-application-programming-interfaces">SEC EDGAR</a></li>
              <li><a href="https://huggingface.co/datasets/TheFinAI/Herculean">Herculean dataset</a> · CC BY 4.0</li>
              <li><a href="https://arxiv.org/abs/2605.14355">Herculean paper</a> · Peng et al.</li>
            </ul>
          </section>
        )}
        <footer>Filing consistency checks for review. No investment advice or trading signals.</footer>
      </main>
    </div>
  );
}
