export type Check = {
  role: string;
  arcrole: string;
  parent: string;
  context_id: string;
  unit_id: string;
  status: "passed" | "failed" | "skipped";
  reason: string | null;
  reported: string | null;
  expected: string | null;
  difference: string | null;
  tolerance: string | null;
  reported_interval: { low: string; high: string } | null;
  expected_interval: { low: string; high: string } | null;
  parent_fact_id: string | null;
  parent_line: number;
  children: { concept: string; value: string; weight: string; line: number; fact_id: string | null }[];
};

export type Finding = {
  rule_id: string;
  label: string;
  concept: string;
  context_id: string;
  unit_id: string | null;
  fact_id: string | null;
  line: number;
  reported: string;
  expected: string;
  difference: string | number | null;
  tolerance: string | null;
  role: string | null;
  message: string;
};

export type Report = {
  filing_id: string;
  filing_hash: string;
  source_kind: string;
  source_url: string | null;
  accession?: string;
  facts_count: number;
  context_count: number;
  reporting_periods?: Record<string, string>;
  engine_version: string;
  run_id?: string;
  cached?: boolean;
  latency_ms?: number;
  summary: Record<Check["status"], number>;
  findings: Finding[];
  checks: Check[];
  issues: string[];
  explanation_status: string;
  explanations: {
    finding_index: number;
    mode: "template" | "model-selected";
    selected_citation: string;
    text: string;
    citations: { key: string; line: number; fact_id: string | null }[];
  }[];
};

export type Filing = {
  filing_id: string;
  ticker: string | null;
  form: string | null;
  period_end: string | null;
  kind: string;
};

type Score = {
  matched: number;
  prediction_only: number;
  label_only: number;
  precision: number | null;
  recall: number | null;
  f1: number | null;
};

export type SnapshotEvaluation = {
  kind: "herculean_snapshot_label_recovery";
  filing_folders: number;
  labelled_folders: number;
  label_rows: number;
  family_results: Record<string, Record<string, number>>;
  calculation_expected_sum_matches: number;
  calculation_example: {
    filing: string;
    source_url: string;
    concept: string;
    reported: string;
    expected: string;
    difference: string;
    tolerance: string;
    unit: string;
    line: number;
  } | null;
};

export type Evaluation = {
  status: "pending" | "measured";
  reason?: string;
  results?: SnapshotEvaluation | {
    filings: number;
    unlabelled_filing_flag_rate: number | null;
    unsupported_labelled_rules: string[];
    all_labelled_rules: {
      overall: Score;
      rules: Record<string, Score>;
      prediction_only: { rule: string; filing: string; concept: string }[];
      label_only: { rule: string; filing: string; concept: string }[];
    };
  };
};
