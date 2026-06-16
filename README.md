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

On deploy, `run_backfill.py` (or `fetch_flow_alerts.py`) loads **both** tables automatically.

### Flow alerts + periscope (recommended)

```bash
export UW_API_KEY=your_key
export DATABASE_URL=postgresql://user:pass@localhost:5432/unusual_whales
python run_backfill.py
```

`fetch_flow_alerts.py` also runs the periscope backfill after flow alerts unless you set `SKIP_PERISCOPE=1`.

### Flow alerts only

```bash
export UW_API_KEY=your_key
export DATABASE_URL=postgresql://user:pass@localhost:5432/unusual_whales
python fetch_flow_alerts.py
```

### Periscope only

```bash
python fetch_periscope.py
```

### Both tables

```bash
python run_backfill.py
```

### Deploy (Railway / Render / Docker)

Set environment variables in your host dashboard:

- `UW_API_KEY`
- `DATABASE_URL`

Start command (any of these work):

```bash
python run_backfill.py
```

Docker:

```bash
docker build -t unusual-whales .
docker run --env-file .env unusual-whales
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
