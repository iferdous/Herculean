import { useState } from "react";
import { getSource } from "./api";
import { conceptName, grouped } from "./format.mjs";
import type { Check, Report } from "./model";

const verdicts = {
  failed: "Mismatch",
  passed: "Within tolerance",
  skipped: "Skipped",
};

function Amount({ name, value }: { name: string; value: string | null }) {
  return <div><dt>{name}</dt><dd>{grouped(value)}</dd></div>;
}

function Calculation({ check, period }: { check: Check; period?: string }) {
  return (
    <details className="calculation">
      <summary>
        <span><b>{conceptName(check.parent)}</b><small title={check.context_id}>{period ?? check.context_id} · {check.unit_id}{check.status === "passed" && ` · ${grouped(check.reported)}`}</small></span>
        <span className={`verdict ${check.status}`}>{verdicts[check.status]}</span>
      </summary>
      <div className="calc-expanded">
        {check.reason && <p>{check.reason}</p>}
        <p className="provenance">Reported fact {check.parent_fact_id ?? "without ID"} · XML line {check.parent_line}</p>
        <div className="table-wrap">
          <table>
            <thead><tr><th>Contributor</th><th>Weight</th><th>Value</th><th>XML line</th></tr></thead>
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

export function Evidence({ report, title, explain }: {
  report: Report;
  title?: string;
  explain?: () => void;
}) {
  const kinds: Record<string, string> = {
    "benchmark-evidence": "Published filing",
    synthetic: "Synthetic fixture",
    "public-replay": "Public filing replay",
    edgar: "SEC filing",
    upload: "Local upload",
    herculean: "Herculean corpus",
  };
  return (
    <section className="evidence" aria-label="Audit results">
      <div className="result-heading">
        <div>
          <h2>Audit evidence</h2>
          <p className="provenance">{title && report.source_kind !== "synthetic" ? `${title} · ` : ""}{kinds[report.source_kind] ?? "Local filing"} · Engine {report.engine_version}
            {report.run_id && (report.cached ? " · Cache hit" : " · Fresh run")}
          </p>
        </div>
        {report.source_url && <a href={report.source_url} target="_blank" rel="noreferrer">View SEC filing</a>}
      </div>

      <dl className="stats">
        <div><dt>Findings</dt><dd>{report.findings.length}</dd></div>
        <div><dt>Checks passed</dt><dd>{report.summary.passed}</dd></div>
        <div><dt>Skipped</dt><dd>{report.summary.skipped}</dd></div>
        <div><dt>Facts read</dt><dd>{report.facts_count}</dd></div>
      </dl>

      {report.source_kind === "benchmark-evidence" && (
        <p className="source-note">Saved failures from the SEC filing. The counts cover the full filing audit.</p>
      )}
      {report.source_kind === "public-replay" && (
        <p className="source-note">Three published balance-sheet values replayed in a reconstructed XBRL fixture.</p>
      )}

      {report.findings.map((finding, index) => (
        <article className="finding" key={`${finding.rule_id}-${finding.line}-${index}`}>
          <div className="finding-heading">
            <h3>{finding.label}</h3>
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
            {report.reporting_periods?.[finding.context_id] && <>{report.reporting_periods[finding.context_id]} · </>}
            Source XML line {finding.line}
            {finding.fact_id && <> · <code>{finding.fact_id}</code></>}
          </p>
          {report.run_id && <SourceExcerpt key={report.run_id} report={report} line={finding.line} />}
          {report.explanations[index]?.mode === "model-selected" && (
            <p>{report.explanations[index].text}</p>
          )}
        </article>
      ))}

      {explain && report.findings.length > 0 && (
        <button className="text-button paid-action" onClick={explain}>Explain first finding (paid)</button>
      )}
      {["budget", "fallback", "unavailable"].includes(report.explanation_status) && (
        <p className="source-note" role="status">Showing local evidence. Model explanation {report.explanation_status === "budget" ? "budget reached" : "unavailable"}.</p>
      )}
      <h3 className="network-title">Calculation relationships</h3>
      {report.checks.length ? report.checks.map((check) => (
        <Calculation key={`${check.role}-${check.arcrole}-${check.parent}-${check.parent_line}`} check={check} period={report.reporting_periods?.[check.context_id]} />
      )) : <p className="source-note">No calculation relationships were tested.</p>}
      {report.issues.length > 0 && (
        <details className="coverage">
          <summary>{report.issues.length} coverage notes</summary>
          <ul>{report.issues.map((issue, index) => <li key={index}>{issue}</li>)}</ul>
        </details>
      )}
    </section>
  );
}
