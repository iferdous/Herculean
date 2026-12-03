import savedBenchmark from "./benchmark-data.json";
import { grouped } from "./format.mjs";
import type { Evaluation, SnapshotEvaluation } from "./model";

function metric(value: number | null) {
  return value === null ? "—" : `${(value * 100).toFixed(1)}%`;
}

function SnapshotResults({ data }: { data: SnapshotEvaluation }) {
  const labels: Record<string, string> = {
    "DQC.US.0015": "Negative values",
    "DQC.US.0117": "Dimensional cross-check",
    "DQC.US.0126": "Non-dimensional calculations",
  };
  const sample = data.calculation_example;
  return (
    <section className="document-panel">
      <h1>Evaluation</h1>
      <p className="intro">Label recovery on the pinned Herculean audit snapshot.</p>
      <dl className="stats">
        <div><dt>Filing folders</dt><dd>{data.filing_folders}</dd></div>
        <div><dt>Assertion rows</dt><dd>{data.label_rows}</dd></div>
        <div><dt>Exact child sums</dt><dd>{data.calculation_expected_sum_matches}</dd></div>
      </dl>
      <div className="table-wrap">
        <table>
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
      <h2>Why the calculation labels were missed</h2>
      <p>{data.family_results["DQC.US.0126"]?.calculation_skipped ?? 0} matched facts had a skipped calculation.
        {" "}{data.family_results["DQC.US.0126"]?.no_matching_calculation ?? 0} had no matching calculation.</p>
      {sample && <>
        <h2>One recovered example</h2>
        <p>The filed value was {grouped(sample.reported)} {sample.unit}. The linkbase implies{" "}
          {grouped(sample.expected)} {sample.unit}. The engine and reference recorded the same sum.</p>
        <p><a href={sample.source_url}>Open the source filing</a></p>
      </>}
      <h2>What the labels establish</h2>
      <p>The downloaded snapshot contains {data.label_rows} assertion rows and {data.filing_folders} folders.
        The published dataset card lists 4,959 assertions and 158 filings. These results describe the downloaded snapshot.
        The labels do not establish corpus-wide precision or a false-positive rate.</p>
      <p><a href="https://huggingface.co/datasets/TheFinAI/Herculean" target="_blank" rel="noreferrer">View benchmark dataset and attribution</a></p>
    </section>
  );
}

export function Scoreboard({ evaluation }: { evaluation: Evaluation | null }) {
  const result = evaluation?.results;
  if (!result || "family_results" in result) {
    return <SnapshotResults data={result ?? savedBenchmark as SnapshotEvaluation} />;
  }
  return (
    <section className="document-panel">
      <h1>Evaluation</h1>
      <p className="intro">Agreement with labelled filing assertions, with coverage and disagreement counts.</p>
          <dl className="stats">
            <div><dt>Filings</dt><dd>{result.filings}</dd></div>
            <div><dt>Micro F1</dt><dd>{metric(result.all_labelled_rules.overall.f1)}</dd></div>
            <div><dt>Flagged unlabelled filings</dt><dd>{metric(result.unlabelled_filing_flag_rate)}</dd></div>
          </dl>
          <div className="table-wrap">
            <table>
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
