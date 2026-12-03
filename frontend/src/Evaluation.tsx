import type { Evaluation } from "./model";

function metric(value: number | null) {
  return value === null ? "—" : `${(value * 100).toFixed(1)}%`;
}

export function Scoreboard({ evaluation }: { evaluation: Evaluation | null }) {
  const result = evaluation?.results;
  return (
    <section className="document-panel">
      <h1>Evaluation</h1>
      <p className="intro">Agreement with labelled filing assertions, with coverage and disagreement counts.</p>
      {!result ? (
        <div className="status-panel">
          <h2>Benchmark run pending</h2>
          <p>The evaluation needs authorized access to Herculean. The case files in Audit demonstrate the mechanics.</p>
          <a href="https://huggingface.co/datasets/TheFinAI/Herculean" target="_blank" rel="noreferrer">View benchmark dataset</a>
        </div>
      ) : (
        <>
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
        </>
      )}
      <h2>What the benchmark covers</h2>
      <p>The dataset card describes 158 filings from fiscal years 2021–2023. The sample was selected around DQC findings. A filing with no observed labels can still contain unlabelled issues.</p>
      <h2>Explanation quality</h2>
      <p>Local tests verify citation pointers and budget refusal. Paid model evaluation is pending.</p>
    </section>
  );
}
