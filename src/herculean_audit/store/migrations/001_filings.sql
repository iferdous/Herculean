CREATE TABLE IF NOT EXISTS filings (
    filing_id VARCHAR PRIMARY KEY,
    accession VARCHAR UNIQUE,
    ticker VARCHAR,
    cik VARCHAR,
    form VARCHAR,
    period_end DATE,
    filed_date DATE,
    source_url VARCHAR,
    kind VARCHAR NOT NULL,
    fingerprint VARCHAR NOT NULL,
    instance_hash VARCHAR NOT NULL,
    parser_version VARCHAR NOT NULL,
    ingested_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS source_documents (
    fingerprint VARCHAR NOT NULL,
    kind VARCHAR NOT NULL,
    name VARCHAR NOT NULL,
    content BLOB NOT NULL,
    PRIMARY KEY (fingerprint, kind, name)
);

CREATE TABLE IF NOT EXISTS facts (
    filing_id VARCHAR NOT NULL,
    ordinal INTEGER NOT NULL,
    concept VARCHAR NOT NULL,
    context_id VARCHAR NOT NULL,
    context_json JSON,
    unit_json JSON,
    fact_id VARCHAR,
    source_line INTEGER NOT NULL,
    decimals VARCHAR,
    value_decimal VARCHAR,
    value_text VARCHAR NOT NULL,
    is_nil BOOLEAN NOT NULL,
    PRIMARY KEY (filing_id, ordinal)
);
