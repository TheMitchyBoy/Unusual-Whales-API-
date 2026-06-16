CREATE TABLE IF NOT EXISTS uw_history (
    id SERIAL PRIMARY KEY,
    raw_json JSONB NOT NULL,
    date DATE NOT NULL,
    content_hash TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (date, content_hash)
);

CREATE INDEX IF NOT EXISTS idx_uw_history_date ON uw_history (date);
