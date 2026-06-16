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

### Flow alerts

Fetch the last 91 days of SPX flow alerts (default):

```bash
export UW_API_KEY=your_key
export DATABASE_URL=postgresql://user:pass@localhost:5432/unusual_whales
python fetch_flow_alerts.py
```

### Periscope (spot GEX exposure)

Fetch Periscope-style market maker exposure data (minute-level and strike-level spot GEX):

```bash
python fetch_periscope.py
```

### Both tables

Populate `uw_history` and `uw_periscope` in one run:

```bash
python run_backfill.py
```

Verify data landed:

```sql
SELECT COUNT(*) FROM uw_history;
SELECT COUNT(*) FROM uw_periscope;
SELECT endpoint, COUNT(*) FROM uw_periscope GROUP BY endpoint;
```

Optional environment variables:

| Variable | Default | Description |
|----------|---------|-------------|
| `TICKER` | `SPX` | Stock/index ticker |
| `DAYS` | `91` | Number of past days to fetch |
| `LIMIT` | `200` | Max flow alerts per day (API max: 200) |
| `PAGE_LIMIT` | `500` | Max strike rows per API page for periscope backfill |

## Database

- **`uw_history`** — flow alert JSON in `raw_json`, query date in `date`, plus `content_hash` for deduplication
- **`uw_periscope`** — Periscope / spot GEX exposure JSON in `raw_json`, with `date`, `ticker`, and `endpoint` (`spot-exposures` or `spot-exposures/strike`)

Re-running either script skips duplicates via `ON CONFLICT DO NOTHING`.

## API endpoints

- Flow alerts: `GET /api/stock/{ticker}/flow-alerts?date=...`
- Periscope data: `GET /api/stock/{ticker}/spot-exposures?date=...` and `GET /api/stock/{ticker}/spot-exposures/strike?date=...`
