import { grouped } from "./format.mjs";
import cases from "./use-cases.json";

const statusLabels: Record<string, { label: string; className: string }> = {
  review: { label: "Needs review", className: "failed" },
  matched: { label: "Matches disclosure", className: "passed" },
  unavailable: { label: "Evidence unavailable", className: "skipped" },
};

export function UseCases() {
  return (
    <section className="document-panel use-cases">
      <h1>Filing QA use cases</h1>
      <p className="intro">
        Three public-source replays compare a tagged fact with an independently reviewed disclosure.
      </p>
      {cases.map((item) => (
        <article className="use-case" key={item.id} id={item.id}>
          <h2>{item.title}</h2>
          <p className="provenance">{item.workflow}</p>
          <p className="case-description">{item.summary}</p>
          <p className="case-expectation">
            <b>Reviewed disclosure</b>{" "}{grouped(item.expected.value)} {item.expected.unit}
            {"instant" in item.expected && <> · {item.expected.instant}</>}
          </p>
          <div className="observation-grid">
            {item.observations.map((observation) => {
              const status = statusLabels[observation.status];
              return (
                <section key={observation.label} className="observation">
                  <h3>{observation.label}</h3>
                  <span className={`verdict ${status.className}`}>{status.label}</span>
                  <dl>
                    <div>
                      <dt>Tagged amount</dt>
                      <dd>{grouped(observation.observed_value)} {observation.observed_unit}</dd>
                    </div>
                    {"instant" in item.expected && (
                      <div><dt>Tagged period</dt><dd>{observation.period_end}</dd></div>
                    )}
                  </dl>
                  {observation.reasons.map((reason) => <p className="observation-reason" key={reason}>{reason}</p>)}
                  {"url" in observation && <div className="observation-source">
                    {"accession" in observation && <p className="provenance">Accession {observation.accession}</p>}
                    <a href={observation.url} target="_blank" rel="noreferrer">View SEC source</a>
                  </div>}
                </section>
              );
            })}
          </div>
          <p className="case-impact">{item.impact}</p>
          <p className="provenance">{item.provenance}</p>
        </article>
      ))}
    </section>
  );
}
