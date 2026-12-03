CREATE TABLE IF NOT EXISTS audit_results (
    filing_id VARCHAR NOT NULL,
    fingerprint VARCHAR NOT NULL,
    engine_version VARCHAR NOT NULL,
    rule_key VARCHAR NOT NULL,
    report JSON NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (filing_id, fingerprint, engine_version, rule_key)
);

CREATE TABLE IF NOT EXISTS audit_runs (
    run_id VARCHAR PRIMARY KEY,
    filing_id VARCHAR NOT NULL,
    fingerprint VARCHAR NOT NULL,
    engine_version VARCHAR NOT NULL,
    rule_key VARCHAR NOT NULL,
    started_at TIMESTAMPTZ NOT NULL,
    finished_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    cached BOOLEAN NOT NULL,
    findings_count INTEGER NOT NULL,
    elapsed_ms DOUBLE NOT NULL
);

CREATE TABLE IF NOT EXISTS ingest_log (
    url VARCHAR NOT NULL,
    status_code INTEGER,
    bytes INTEGER NOT NULL,
    fetched_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    error VARCHAR
);
