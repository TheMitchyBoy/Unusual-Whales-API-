#!/usr/bin/env python3
"""Backfill Unusual Whales Periscope (spot GEX exposure) data into PostgreSQL."""

import json
import os
import sys
import time
from datetime import datetime, timedelta

import psycopg2
import requests

from fetch_flow_alerts import alert_hash, ensure_schema, get_headers

API_BASE = "https://api.unusualwhales.com/api/stock/{ticker}"
DEFAULT_TICKER = "SPX"
DEFAULT_DAYS = 91
DEFAULT_PAGE_LIMIT = 500


def insert_rows(cur, ticker: str, endpoint: str, date: str, items: list[dict]) -> int:
    inserted = 0
    for item in items:
        cur.execute(
            """
            INSERT INTO uw_periscope (raw_json, date, ticker, endpoint, content_hash)
            VALUES (%s, %s, %s, %s, %s)
            ON CONFLICT DO NOTHING
            """,
            (json.dumps(item), date, ticker, endpoint, alert_hash(item)),
        )
        inserted += cur.rowcount
    return inserted


def request_json(
    url: str,
    headers: dict,
    params: dict,
    label: str,
) -> list[dict]:
    for attempt in range(5):
        response = requests.get(url, headers=headers, params=params, timeout=30)
        if response.ok:
            return response.json().get("data", [])

        if response.status_code == 429 and attempt < 4:
            wait = 2 ** attempt
            print(f"{label}: rate limited, retrying in {wait}s", file=sys.stderr)
            time.sleep(wait)
            continue

        print(f"{label}: request failed ({response.status_code})", file=sys.stderr)
        return []

    return []


def fetch_spot_exposures(headers: dict, ticker: str, date: str) -> list[dict]:
    return request_json(
        f"{API_BASE.format(ticker=ticker)}/spot-exposures",
        headers,
        {"date": date},
        f"{date} spot-exposures",
    )


def fetch_spot_exposures_by_strike(
    headers: dict,
    ticker: str,
    date: str,
    page_limit: int,
) -> list[dict]:
    items: list[dict] = []
    page = 0

    while True:
        batch = request_json(
            f"{API_BASE.format(ticker=ticker)}/spot-exposures/strike",
            headers,
            {"date": date, "limit": page_limit, "page": page},
            f"{date} spot-exposures/strike page {page}",
        )
        if not batch:
            break

        items.extend(batch)
        if len(batch) < page_limit:
            break
        page += 1
        time.sleep(0.1)

    return items


def fetch_and_store(
    ticker: str = DEFAULT_TICKER,
    days: int = DEFAULT_DAYS,
    page_limit: int = DEFAULT_PAGE_LIMIT,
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

                minute_rows = fetch_spot_exposures(headers, ticker, date)
                inserted += insert_rows(
                    cur, ticker, "spot-exposures", date, minute_rows
                )

                strike_rows = fetch_spot_exposures_by_strike(
                    headers, ticker, date, page_limit
                )
                inserted += insert_rows(
                    cur, ticker, "spot-exposures/strike", date, strike_rows
                )

                print(
                    f"{date}: fetched {len(minute_rows)} minute rows, "
                    f"{len(strike_rows)} strike rows"
                )
                time.sleep(0.2)

        conn.commit()

    print(f"Done. Inserted {inserted} new periscope rows for {ticker}.")


if __name__ == "__main__":
    ticker = os.getenv("TICKER", DEFAULT_TICKER)
    days = int(os.getenv("DAYS", DEFAULT_DAYS))
    page_limit = int(os.getenv("PAGE_LIMIT", DEFAULT_PAGE_LIMIT))
    fetch_and_store(ticker=ticker, days=days, page_limit=page_limit)
