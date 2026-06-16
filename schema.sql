CREATE TABLE IF NOT EXISTS uw_history (
    id SERIAL PRIMARY KEY,
    raw_json JSONB NOT NULL,
    date DATE NOT NULL,
    content_hash TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (date, content_hash)
);

CREATE INDEX IF NOT EXISTS idx_uw_history_date ON uw_history (date);

CREATE TABLE IF NOT EXISTS uw_periscope (
    id SERIAL PRIMARY KEY,
    raw_json JSONB NOT NULL,
    date DATE NOT NULL,
    ticker TEXT NOT NULL,
    endpoint TEXT NOT NULL,
    content_hash TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (date, ticker, endpoint, content_hash)
);

CREATE INDEX IF NOT EXISTS idx_uw_periscope_date ON uw_periscope (date);
CREATE INDEX IF NOT EXISTS idx_uw_periscope_ticker ON uw_periscope (ticker);
CREATE INDEX IF NOT EXISTS idx_uw_periscope_endpoint ON uw_periscope (endpoint);
