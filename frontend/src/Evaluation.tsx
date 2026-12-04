import savedBenchmark from "./benchmark-data.json";
import oracle from "../../docs/measurements/arelle-corpus.json";
import apiTiming from "../../docs/measurements/representative-api-m3.json";
import controls from "../../docs/measurements/sec-balance-controls.json";
import { grouped } from "./format.mjs";
import type { Evaluation, SnapshotEvaluation } from "./model";

const measurements = "https://github.com/iferdous/Herculean/blob/main/docs/measurements";

function metric(value: number | null) {
  return value === null ? "—" : `${(value * 100).toFixed(1)}%`;
}

function FilingLatency() {
  const largest = apiTiming.profiles.reduce((max, item) => item.facts > max.facts ? item : max);
  const baseline = largest.before.cold_upload.p50_ms;
  const faster = largest.after.cold_upload.p50_ms;
  return (
    <section className="benchmark-section">
      <h2>How long an audit takes</h2>
      <p>Median local upload and audit time for a {grouped(largest.facts)}-fact SEC filing. Bulk DuckDB inserts removed most of the write overhead.</p>
      <dl className="latency-bars" aria-label="Median cold upload time on the largest measured filing">
        <div><dt>Row-by-row writes</dt><dd>{(baseline / 1000).toFixed(2)} s</dd><span aria-hidden="true" /></div>
        <div><dt>Batched writes</dt><dd>{(faster / 1000).toFixed(2)} s</dd><span aria-hidden="true" style={{ width: `${faster / baseline * 100}%` }} /></div>
      </dl>
      <p className="provenance">{apiTiming.requests_per_path_per_filing} sequential requests per path and version on an Apple M3. <a href={`${measurements}/representative-api-m3.json`}>Timing receipt for all three filing sizes</a></p>
    </section>
  );
}

function SnapshotResults({ data, fallback }: { data: SnapshotEvaluation; fallback: string | null }) {
  const labels: Record<string, string> = {
    "DQC.US.0015": "Negative values",
    "DQC.US.0117": "Dimensional cross-check",
    "DQC.US.0126": "Non-dimensional calculations",
  };
  const sample = data.calculation_example;
  const calculation = data.family_results["DQC.US.0126"];
  return (
    <section className="document-panel">
      <h1>Benchmarks</h1>
      <p className="intro">Exact fact extraction, recovery of known discrepancies, and the cost of auditing a new filing.</p>
      {fallback && <p className="snapshot-note">{fallback}</p>}
      <div className="benchmark-overview">
        <div>
          <h2>Fact extraction</h2>
          <strong>{grouped(oracle.matched)}</strong>
          <p>Tagged fact records matched Arelle across all {oracle.filing_folders} filing folders.</p>
          <a href={`${measurements}/arelle-corpus.json`}>Independent comparison receipt</a>
        </div>
        <div>
          <h2>Calculation labels</h2>
          <strong>{data.calculation_expected_sum_matches}<span> / {calculation?.labels ?? 0}</span></strong>
          <p>Non-dimensional labels recovered with the same child sum as the benchmark.</p>
          <a href="https://github.com/iferdous/Herculean/blob/main/frontend/src/benchmark-data.json">Label recovery receipt</a>
        </div>
      </div>
      <FilingLatency />
      <section className="benchmark-section">
        <h2>Which checks recovered labels</h2>
        <div className="table-wrap" role="region" aria-label="Rule family results" tabIndex={0}>
          <table className="numeric-table">
            <thead><tr><th scope="col">Rule family</th><th scope="col">Labels</th><th scope="col">In scope</th><th scope="col">Recovered</th></tr></thead>
            <tbody>
              {Object.entries(data.family_results).map(([family, counts]) => (
                <tr key={family}>
                  <th scope="row">{labels[family] ?? family}</th>
                  <td>{counts.labels}</td><td>{counts.in_scope ?? 0}</td><td>{counts.recovered ?? 0}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <h3>Why the calculation labels were missed</h3>
        <p>Herculean skipped {calculation?.calculation_skipped ?? 0} calculations and couldn’t match {calculation?.no_matching_calculation ?? 0} of the labels to a calculation.</p>
        {sample && <p><a href={sample.source_url}>Inspect the NFiniTi filing that produced a recovered discrepancy</a></p>}
      </section>
      <section className="benchmark-section">
        <h2>What happens when the numbers agree</h2>
        <p>All {controls.unchanged_passed} selected annual balance-sheet totals agreed with SEC Company Facts and stayed clear for the tested rule. The same rule flagged all {controls.mutations_detected} paired tests after a deliberate change to assets.</p>
        <p><a href={`${measurements}/sec-balance-controls.json`}>Review the control filings and mutations</a></p>
      </section>
      <section className="benchmark-section">
        <h2>What the benchmark covers</h2>
        <p>The pinned download supplies {data.label_rows} assertion rows in {data.filing_folders} filing folders. The dataset card lists 4,959 assertions and 158 filings. The measured cohort was selected around known issues, so benchmark-wide precision and false-positive rates remain unmeasured.</p>
        <p><a href="https://github.com/iferdous/Herculean/blob/main/docs/benchmark-replay.md">Method, exclusions, and reproduction steps</a></p>
      </section>
    </section>
  );
}

export function Scoreboard({ evaluation, connected }: { evaluation: Evaluation | null; connected: boolean | null }) {
  const result = evaluation?.results;
  if (!result || "family_results" in result) {
    const fallback = result ? null : connected === false
      ? "Showing saved evaluation snapshot — live API not connected."
      : connected === null ? "Showing saved evaluation snapshot while checking the live API."
      : "Showing saved evaluation snapshot. The connected API has no evaluation results yet.";
    return <SnapshotResults data={result ?? savedBenchmark as SnapshotEvaluation} fallback={fallback} />;
  }
  return (
    <section className="document-panel">
      <h1>Benchmarks</h1>
      <p className="intro">Agreement with labelled filing assertions, with coverage and disagreement counts.</p>
          <dl className="stats">
            <div><dt>Filings</dt><dd>{result.filings}</dd></div>
            <div><dt>Micro F1</dt><dd>{metric(result.all_labelled_rules.overall.f1)}</dd></div>
            <div><dt>Flagged unlabelled filings</dt><dd>{metric(result.unlabelled_filing_flag_rate)}</dd></div>
          </dl>
          <div className="table-wrap" role="region" aria-label="Evaluation scores" tabIndex={0}>
            <table className="numeric-table">
              <thead><tr><th>Rule</th><th>Matched</th><th>Prediction only</th><th>Label only</th><th>Precision</th><th>Recall</th><th>F1</th></tr></thead>
              <tbody>{Object.entries(result.all_labelled_rules.rules).map(([rule, score]) => (
                <tr key={rule}><th scope="row">{rule}</th><td>{score.matched}</td><td>{score.prediction_only}</td><td>{score.label_only}</td><td>{metric(score.precision)}</td><td>{metric(score.recall)}</td><td>{metric(score.f1)}</td></tr>
              ))}</tbody>
            </table>
          </div>
          {result.unsupported_labelled_rules.length > 0 && <p>{result.unsupported_labelled_rules.length} labelled rules lack implementations.</p>}
          <h2>Disagreements</h2>
          {([
            ["Prediction only", result.all_labelled_rules.prediction_only],
            ["Label only", result.all_labelled_rules.label_only],
          ] as const).map(([label, rows]) => (
            <details className="coverage" key={label}>
              <summary>{label} ({rows.length})</summary>
              <ul>{rows.slice(0, 10).map((row, index) => (
                <li key={index}>{row.rule} · {row.filing} · {row.concept}</li>
              ))}</ul>
            </details>
          ))}
      <h2>What the benchmark covers</h2>
      <p>The dataset card describes 158 filings from fiscal years 2021–2023. The sample was selected around DQC findings. A filing with no observed labels can still contain unlabelled issues.</p>
      <h2>Explanation quality</h2>
      <p>Local tests verify citation pointers and budget refusal. Paid model evaluation is pending.</p>
    </section>
  );
}
