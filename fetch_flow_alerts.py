#!/usr/bin/env python3
"""Backfill Unusual Whales flow alerts into PostgreSQL."""

import hashlib
import json
import os
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path

import psycopg2
import requests

SCHEMA_SQL = """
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
"""

BASE_URL = "https://api.unusualwhales.com/api/stock/{ticker}/flow-alerts"
DEFAULT_TICKER = "SPX"
DEFAULT_DAYS = 91
DEFAULT_LIMIT = 200


def alert_hash(item: dict) -> str:
    payload = json.dumps(item, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def ensure_schema(conn) -> None:
    schema_path = Path(__file__).resolve().parent / "schema.sql"
    schema_sql = schema_path.read_text() if schema_path.is_file() else SCHEMA_SQL

    with conn.cursor() as cur:
        cur.execute(schema_sql)
    conn.commit()


def get_headers() -> dict[str, str]:
    api_key = os.getenv("UW_API_KEY")
    if not api_key:
        raise RuntimeError("UW_API_KEY environment variable is required")

    return {
        "Authorization": f"Bearer {api_key}",
        "Accept": "application/json",
        "UW-CLIENT-API-ID": "100001",
    }


def fetch_and_store(
    ticker: str = DEFAULT_TICKER,
    days: int = DEFAULT_DAYS,
    limit: int = DEFAULT_LIMIT,
) -> None:
    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        raise RuntimeError("DATABASE_URL environment variable is required")

    headers = get_headers()
    inserted = 0

    with psycopg2.connect(database_url) as conn:
        ensure_schema(conn)

        with conn.cursor() as cur:
            for i in range(days):
                date = (datetime.now() - timedelta(days=i)).strftime("%Y-%m-%d")

                response = requests.get(
                    BASE_URL.format(ticker=ticker),
                    headers=headers,
                    params={"date": date, "limit": limit},
                    timeout=30,
                )

                if not response.ok:
                    print(
                        f"{date}: request failed ({response.status_code})",
                        file=sys.stderr,
                    )
                    continue

                data = response.json().get("data", [])
                for item in data:
                    cur.execute(
                        """
                        INSERT INTO uw_history (raw_json, date, content_hash)
                        VALUES (%s, %s, %s)
                        ON CONFLICT DO NOTHING
                        """,
                        (json.dumps(item), date, alert_hash(item)),
                    )
                    inserted += cur.rowcount

                print(f"{date}: fetched {len(data)} alerts")
                time.sleep(0.2)

        conn.commit()

    print(f"Done. Inserted {inserted} new rows for {ticker}.")


if __name__ == "__main__":
    ticker = os.getenv("TICKER", DEFAULT_TICKER)
    days = int(os.getenv("DAYS", DEFAULT_DAYS))
    limit = int(os.getenv("LIMIT", DEFAULT_LIMIT))
    fetch_and_store(ticker=ticker, days=days, limit=limit)

    if os.getenv("SKIP_PERISCOPE", "").lower() not in ("1", "true", "yes"):
        from fetch_periscope import fetch_and_store as fetch_periscope_store

        page_limit = int(os.getenv("PAGE_LIMIT", "500"))
        fetch_periscope_store(ticker=ticker, days=days, page_limit=page_limit)
