# Unusual Whales API

Backfill SPX (or any ticker) flow alerts from the [Unusual Whales API](https://api.unusualwhales.com/docs) into PostgreSQL.

## Setup

1. Create a PostgreSQL database (schema is applied automatically on first run, or manually via `psql "$DATABASE_URL" -f schema.sql`).

2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Copy `.env.example` to `.env` and set your credentials:

- `UW_API_KEY` — Unusual Whales API bearer token
- `DATABASE_URL` — PostgreSQL connection string

## Usage

Fetch the last 91 days of SPX flow alerts (default):

```bash
export UW_API_KEY=your_key
export DATABASE_URL=postgresql://user:pass@localhost:5432/unusual_whales
python fetch_flow_alerts.py
```

Optional environment variables:

| Variable | Default | Description |
|----------|---------|-------------|
| `TICKER` | `SPX` | Stock/index ticker |
| `DAYS` | `91` | Number of past days to fetch |
| `LIMIT` | `200` | Max alerts per day (API max: 200) |

## Database

Rows are stored in `uw_history` with the full alert JSON in `raw_json`, the query date in `date`, and a `content_hash` for deduplication. Re-running the script skips duplicates via `ON CONFLICT DO NOTHING`.

## API endpoint

This script uses `GET /api/stock/{ticker}/flow-alerts` with a `date` query parameter, matching the backfill pattern for historical flow alert data.
