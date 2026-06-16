#!/usr/bin/env python3
"""Backfill Unusual Whales flow alerts into PostgreSQL."""

import hashlib
import json
import os
import sys
import time
from datetime import datetime, timedelta

import psycopg2
import requests

BASE_URL = "https://api.unusualwhales.com/api/stock/{ticker}/flow-alerts"
DEFAULT_TICKER = "SPX"
DEFAULT_DAYS = 91
DEFAULT_LIMIT = 200


def alert_hash(item: dict) -> str:
    payload = json.dumps(item, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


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
