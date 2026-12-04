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
  { id: benchmarkCase.filing_id, title: "NFiniTi · FY 2023", detail: "Original 10-K · Cash flow" },
  { id: "0000320193-23-000106", legacyId: "replay-aapl-2023", title: "Apple · FY 2023", detail: "Original 10-K · Balance sheet" },
  { id: "0000950170-23-035122", legacyId: "replay-msft-2023", title: "Microsoft · FY 2023", detail: "Original 10-K · Balance sheet" },
  { id: "sample-mismatch", title: "Synthetic mismatch", detail: "Rounding test fixture" },
];
const pages = ["Filing audit", "Use cases", "Benchmarks", "About"] as const;
type Page = typeof pages[number];
const routes: Record<Page, string> = {
  "Filing audit": "#audit",
  "Use cases": "#use-cases",
  Benchmarks: "#evaluation",
  About: "#about",
};
const repo = "https://github.com/iferdous/Herculean";

function currentPage(): Page {
  return pages.find((item) => routes[item] === window.location.hash) ?? "Filing audit";
}

function currentSample(): string {
  const requested = new URLSearchParams(window.location.search).get("case");
  return samples.find((sample) =>
    sample.id === requested || sample.legacyId === requested)?.id ?? benchmarkCase.filing_id;
}

export function App() {
  const [page, setPage] = useState(currentPage);
  const [selection, setSelection] = useState(currentSample);
  const [report, setReport] = useState<Report>(() => snapshots[currentSample()]);
  const [filings, setFilings] = useState<Filing[]>([]);
  const [paid, setPaid] = useState(false);
  const [connected, setConnected] = useState<boolean | null>(staticDemo ? false : null);
  const [evaluation, setEvaluation] = useState<Evaluation | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (staticDemo) return;
    let active = true;
    const endpoints = ["/filings", "/eval", "/health"];
    void Promise.allSettled([getFilings(), getEvaluation(), getHealth()]).then((results) => {
      if (!active) return;
      for (const [index, result] of results.entries()) {
        if (result.status === "rejected") {
          console.error(`Audit API ${endpoints[index]} request failed`, result.reason);
        }
      }
      const [filingList, benchmark, health] = results;
      if (filingList.status === "fulfilled" && benchmark.status === "fulfilled" && health.status === "fulfilled") {
        setFilings(filingList.value.items);
        setEvaluation(benchmark.value);
        setPaid(health.value.paid_explainer_enabled);
        setConnected(true);
      } else {
        setConnected(false);
      }
    });
    return () => { active = false; };
  }, []);

  useEffect(() => {
    const navigate = () => {
      if (Object.values(routes).includes(window.location.hash)) {
        setPage(currentPage());
        window.scrollTo(0, 0);
        document.getElementById("main-content")?.focus({ preventScroll: true });
      } else if (!window.location.hash) {
        setPage("Filing audit");
      }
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
  const selectedFiling = options.find((option) => option.id === selection);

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
      <a className="skip-link" href="#main-content" onClick={(event) => {
        event.preventDefault();
        document.getElementById("main-content")?.focus();
      }}>Skip to content</a>
      <header className="masthead">
        <div className="masthead-inner">
          <a className="brand" href="#audit"><span className="mark" aria-hidden="true">H</span>Herculean Audit</a>
          <nav aria-label="Workspace navigation">
            {pages.map((item) => (
              <a key={item} href={routes[item]} aria-current={item === page ? "page" : undefined}>{item}</a>
            ))}
          </nav>
          <div className="masthead-actions">
            <span role="status" className="connection-status" data-connected={connected === true}>
              {connected === null ? "Checking live API…" : connected ? "Live API: connected" : "Saved demo only"}
            </span>
            <a className="project-link" href={repo}>GitHub<span className="outbound" aria-hidden="true" /></a>
          </div>
        </div>
      </header>
      <main id="main-content" tabIndex={-1}>
        {page === "Filing audit" && (
          <>
            <header className="page-header">
              <h1>Audit the numbers machines read.</h1>
              <div className="page-intro">
                <p className="intro">Herculean replays calculation links in SEC filings and traces discrepancies to the original tagged facts.</p>
                <a href="#evaluation">See benchmark results</a>
              </div>
            </header>
            <div className="audit-grid">
              <section className="case-panel" aria-label="Audit inputs">
                <h2>Filing cases</h2>
                <fieldset className="case-list" disabled={busy}>
                  <legend className="sr-only">Choose a filing</legend>
                  {options.map((option) => (
                    <label key={option.id} className="case-option">
                      <input type="radio" name="filing" value={option.id} checked={selection === option.id}
                        onChange={() => select(option.id)} />
                      <span><b>{option.title}</b><small>{option.detail}</small></span>
                    </label>
                  ))}
                </fieldset>
                <label className="case-picker">
                  <span>Filing cases</span>
                  <select value={selection} disabled={busy} onChange={(event) => select(event.target.value)}>
                    {options.map((option) => <option key={option.id} value={option.id}>{option.title}</option>)}
                  </select>
                </label>
                {canRunSelected && <button className="primary" type="button" disabled={busy} onClick={() => void run()}>
                  {busy ? "Auditing…" : "Run audit"}
                </button>}
                {!staticDemo && <div className="upload">
                  <label htmlFor="file">Audit your own filing</label>
                  <input id="file" type="file" accept=".xml,.zip" disabled={busy || !connected}
                    onChange={(event) => {
                      const file = event.currentTarget.files?.[0];
                      event.currentTarget.value = "";
                      if (file) void run(file);
                    }} />
                  <small>{connected ? "Extracted XML or flat ZIP. Uploads stay in the local store."
                    : connected === null ? "Checking the local API…" : "Start the local API and reload to run uploads."}</small>
                </div>}
                {staticDemo && <a className="setup-link" href={`${repo}#run-a-batch-review`}>Audit your own filing<span className="outbound" aria-hidden="true" /></a>}
                <div aria-live="polite">{busy && <p className="provenance">Reading facts and running checks.</p>}</div>
                {error && <p role="alert" className="error">{error}</p>}
              </section>
              {report.filing_id === selection ? <Evidence key={report.filing_id} report={report} title={selectedFiling?.title}
                showCashFlowTrace={report.filing_id === benchmarkCase.filing_id}
                explain={paid && !busy && report.run_id &&
                  ["synthetic", "public-replay", "edgar"].includes(report.source_kind)
                  ? () => void run(undefined, true) : undefined} /> : (
                <section className="evidence evidence-empty" aria-label="Audit results">
                  <h2>{selectedFiling?.title ?? "Selected filing"}</h2>
                  <p>{busy ? "Reading the tagged facts and calculation links." : "Run the audit to load evidence for this filing."}</p>
                </section>
              )}
            </div>
          </>
        )}
        {page === "Use cases" && <UseCases />}
        {page === "Benchmarks" && <Scoreboard evaluation={evaluation} connected={connected} />}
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
        <footer>
          <span>Herculean Audit</span>
          <a className="footer-project-link" href={repo}>GitHub<span className="outbound" aria-hidden="true" /></a>
          <a href={`${repo}/blob/main/docs/validation.md`}>Method and limits</a>
        </footer>
      </main>
    </div>
  );
}
