import { useState } from "react";
import { getSource } from "./api";
import { conceptName, grouped } from "./format.mjs";
import type { Check, Finding, Report } from "./model";

const verdicts = {
  failed: "Mismatch",
  passed: "Within tolerance",
  skipped: "Skipped",
};

function Amount({ name, value }: { name: string; value: string | null }) {
  return <div><dt>{name}</dt><dd>{grouped(value)}</dd></div>;
}

function Calculation({ check, period, title, initiallyOpen }: {
  check: Check;
  period?: string;
  title?: string;
  initiallyOpen?: boolean;
}) {
  return (
    <details className="calculation" open={initiallyOpen || undefined}>
      <summary>
        <span><b title={check.parent}>{title ?? conceptName(check.parent)}</b><small title={check.context_id}>{period ?? check.context_id} · {check.unit_id}{check.status === "passed" && ` · ${grouped(check.reported)}`}</small></span>
        <span className={`verdict ${check.status}`}>{verdicts[check.status]}</span>
      </summary>
      <div className="calc-expanded">
        {check.reason && <p>{check.reason}</p>}
        <p className="provenance">Reported fact {check.parent_fact_id ?? "without ID"} · XML line {check.parent_line}</p>
        <div className="table-wrap" tabIndex={0} role="region" aria-label="Signed calculation inputs">
          <table className="numeric-table">
            <thead><tr><th scope="col">Contributor</th><th scope="col">Weight</th><th scope="col">Value</th><th scope="col">XML line</th></tr></thead>
            <tbody>{check.children.map((child) => (
              <tr key={child.concept}>
                <th scope="row" title={child.concept}>{conceptName(child.concept)}</th>
                <td>{child.weight}</td><td>{grouped(child.value)}</td><td>{child.line}</td>
              </tr>
            ))}</tbody>
          </table>
        </div>
        {check.reported_interval && check.expected_interval && (
          <p className="provenance">
            Reported interval {grouped(check.reported_interval.low)} to {grouped(check.reported_interval.high)}.
            {" "}Calculated interval {grouped(check.expected_interval.low)} to {grouped(check.expected_interval.high)}.
          </p>
        )}
      </div>
    </details>
  );
}

function SourceExcerpt({ report, line }: { report: Report; line: number }) {
  const [source, setSource] = useState<Awaited<ReturnType<typeof getSource>> | null>(null);
  const [status, setStatus] = useState("");
  async function load() {
    setStatus("Loading source…");
    try {
      setSource(await getSource(report.filing_id, line));
      setStatus("");
    } catch {
      setStatus("The source excerpt is unavailable.");
    }
  }
  return (
    <div className="xml-source">
      {!source && <button className="text-button" onClick={() => void load()}>Show XML excerpt</button>}
      {status && <p className="provenance" role="status">{status}</p>}
      {source && <pre aria-label="Source XML excerpt">{source.lines.map((entry) => (
        <span key={entry.line} className={entry.line === line ? "target-line" : undefined}>
          {entry.line} {entry.text}{entry.truncated && "…"}{"\n"}
        </span>
      ))}</pre>}
    </div>
  );
}

function usd(value: string, showPlus = false) {
  const amount = grouped(value.replace(/^[+-]/, ""));
  if (value.startsWith("-")) return `−$${amount}`;
  return `${showPlus ? "+" : ""}$${amount}`;
}

function CashFlowTrace({ finding }: { finding: Finding }) {
  const reported = Math.abs(Number(finding.reported));
  const calculated = Math.abs(Number(finding.expected));
  const scale = Math.max(reported, calculated) * 1.16;
  const tolerance = finding.tolerance ?? "0";
  const displayedTolerance = /^\d+\.\d$/.test(tolerance) ? `${tolerance}0` : tolerance;

  return (
    <article className="cashflow-trace">
      <h3>Operating cash flow changes sign</h3>
      <dl className="trace-values">
        <div><dt>Reported in the filing</dt><dd>{usd(finding.reported)}</dd></div>
        <div><dt>Computed from the linkbase</dt><dd>{usd(finding.expected, true)}</dd></div>
      </dl>
      <div className="trace-scale" aria-hidden="true">
        <div className="trace-half trace-negative"><span style={{ width: `${reported / scale * 100}%` }} /></div>
        <div className="trace-half trace-positive"><span style={{ width: `${calculated / scale * 100}%` }} /></div>
      </div>
      <dl className="trace-measures">
        <div><dt>Absolute gap</dt><dd>{usd(String(finding.difference).replace(/^-/, ""))}</dd></div>
        <div><dt>Rounding tolerance</dt><dd>{usd(displayedTolerance)}</dd></div>
      </dl>
    </article>
  );
}

function FindingDetails({ finding, period, report, index }: {
  finding: Finding;
  period?: string;
  report: Report;
  index: number;
}) {
  return (
    <article className="finding">
      <div className="finding-heading">
        <h3>{finding.label.replace(/^\[|\]$/g, "")}</h3>
        <code>{finding.rule_id}</code>
      </div>
      <p>{finding.message}</p>
      <dl className="amounts">
        <Amount name="Reported" value={finding.reported} />
        <Amount name="Expected" value={finding.expected} />
        <Amount name="Difference" value={String(finding.difference ?? "—")} />
        <Amount name="Tolerance" value={finding.tolerance} />
      </dl>
      <p className="provenance" title={finding.context_id}>
        {period && <>{period} · </>}
        Source XML line {finding.line}
        {finding.fact_id && <> · <code>{finding.fact_id}</code></>}
      </p>
      {report.run_id && <SourceExcerpt key={report.run_id} report={report} line={finding.line} />}
      {report.explanations[index]?.mode === "model-selected" && <p>{report.explanations[index].text}</p>}
    </article>
  );
}

export function Evidence({ report, title, showCashFlowTrace, explain }: {
  report: Report;
  title?: string;
  showCashFlowTrace?: boolean;
  explain?: () => void;
}) {
  const kinds: Record<string, string> = {
    "benchmark-evidence": "Original SEC filing · Saved audit",
    "edgar-balance": "Parsed from original SEC 10-K",
    synthetic: "Synthetic fixture",
    "public-replay": "Public filing replay",
    edgar: "SEC filing",
    upload: "Local upload",
    herculean: "Herculean corpus",
  };
  const cashFlow = showCashFlowTrace ? report.findings[0] : undefined;
  const selectedBalance = report.source_kind === "edgar-balance";
  const findings = report.findings.map((finding, index) => (
    <FindingDetails key={`${finding.rule_id}-${finding.line}-${index}`} finding={finding} report={report}
      period={report.reporting_periods?.[finding.context_id]} index={index} />
  ));
  return (
    <section className="evidence" aria-label="Audit results">
      <div className="result-heading">
        <h2>{title ?? "Audit results"}</h2>
        <div className="result-meta">
          <p className="provenance">{kinds[report.source_kind] ?? "Local filing"}
            {report.accession && <> · Accession {report.accession}</>}
            {report.run_id && (report.cached ? " · Cache hit" : " · Fresh run")}
          </p>
          {report.source_url && <a href={report.source_url} target="_blank" rel="noreferrer">View SEC filing<span className="outbound" aria-hidden="true" /></a>}
        </div>
      </div>

      {cashFlow && <>
        <CashFlowTrace finding={cashFlow} />
        <p className="case-consequence">The linkbase applies a −1 weight to the already negative net loss. A data feed that recomputes this subtotal would publish an inflow.</p>
      </>}
      {report.source_kind === "public-replay" && (
        <p className="source-note">Three published balance-sheet values replayed in a reconstructed XBRL fixture.</p>
      )}
      {selectedBalance && <p className="source-note">Two year-end balance-sheet checks from the original calculation linkbase.</p>}
      {!cashFlow && findings}

      {explain && report.findings.length > 0 && (
        <button className="text-button paid-action" onClick={explain}>Explain first finding (paid)</button>
      )}
      {["budget", "fallback", "unavailable"].includes(report.explanation_status) && (
        <p className="source-note" role="status">Showing local evidence. Model explanation {report.explanation_status === "budget" ? "budget reached" : "unavailable"}.</p>
      )}
      <h3 className="network-title">{cashFlow ? "Trace the calculation" : "Calculation relationships"}</h3>
      {report.checks.length ? report.checks.map((check) => (
        <Calculation key={`${check.role}-${check.arcrole}-${check.parent}-${check.parent_line}`} check={check}
          period={report.reporting_periods?.[check.context_id]}
          title={cashFlow?.concept === check.parent ? "Net cash from operating activities" : undefined}
          initiallyOpen={selectedBalance || (cashFlow?.context_id === check.context_id && cashFlow.concept === check.parent)} />
      )) : <p className="source-note">No calculation relationships were tested.</p>}
      {cashFlow && <details className="coverage findings-detail"><summary>Full finding details</summary>{findings}</details>}
      {report.issues.length > 0 && (
        <details className="coverage">
          <summary>{report.issues.length} coverage notes</summary>
          <ul>{report.issues.map((issue, index) => <li key={index}>{issue}</li>)}</ul>
        </details>
      )}
      <dl className="stats audit-stats" aria-label={selectedBalance ? "Selected check counts and filing size" : "Full audit counts"}>
        <div><dt>Findings</dt><dd>{report.findings.length}</dd></div>
        <div><dt>Passed</dt><dd>{report.summary.passed}</dd></div>
        <div><dt>Skipped</dt><dd>{report.summary.skipped}</dd></div>
        <div><dt>Facts read</dt><dd>{report.facts_count}</dd></div>
      </dl>
    </section>
  );
}
