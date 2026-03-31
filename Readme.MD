# Music Data Lakehouse

A production-grade data lakehouse built on the **Medallion Architecture** (Bronze → Silver → Gold), ingesting live music chart data from the Last.fm API into Delta Lake tables, with dbt models producing business-ready analytical views in PostgreSQL.

## Architecture

```
Last.fm API
    │
    ▼
Bronze Layer          Raw Delta Lake tables — append-only, exact API response
    │                 raw_tracks / raw_artists / raw_tags
    ▼
Silver Layer          Cleaned Delta Lake tables — typed, deduplicated, validated
    │                 silver_tracks / silver_artists / silver_tags
    ▼
PostgreSQL            Silver data loaded for dbt to query
    │
    ▼
Gold Layer (dbt)      Business-ready analytical tables
                      top_tracks / top_artists / genre_reach
```

## Tech Stack

| Tool | Purpose |
|------|---------|
| Python | Extraction, transformation, orchestration |
| Last.fm API | Music chart data source |
| Delta Lake | ACID-compliant Bronze and Silver storage |
| pandas | Data cleaning and type casting |
| PostgreSQL (Docker) | Analytical query engine |
| dbt | Gold layer modelling and data quality tests |

## Project Structure

```
music-lakehouse/
├── .env                          # API keys and DB credentials (not committed)
├── docker-compose.yml            # PostgreSQL container
├── requirements.txt              # Python dependencies
├── ingestion/
│   └── extract.py                # Bronze: Last.fm API → Delta Lake
├── pipeline/
│   ├── bronze_to_silver.py       # Silver: clean and type-cast Bronze data
│   └── silver_to_postgres.py     # Load Silver into PostgreSQL for dbt
├── dbt_project/
│   ├── dbt_project.yml
│   ├── profiles.yml
│   └── models/
│       ├── staging/              # Views over Silver tables
│       │   ├── stg_tracks.sql
│       │   ├── stg_artists.sql
│       │   └── stg_tags.sql
│       └── marts/                # Gold business models
│           ├── top_tracks.sql
│           ├── top_artists.sql
│           ├── genre_reach.sql
│           └── schema.yml        # 16 data quality tests
└── data/
    ├── bronze/                   # Delta Lake raw tables
    └── silver/                   # Delta Lake clean tables
```

## Medallion Layers

### Bronze — Raw Landing Zone
- Pulls global top 100 tracks, artists, and genre tags from Last.fm
- Writes to Delta Lake with `mode=append` — every run adds a new snapshot, nothing is overwritten
- Preserves full history for reprocessing if downstream logic changes
- Delta Lake provides ACID transactions and time travel on all tables

### Silver — Cleaned Layer
- Strips whitespace from all string columns
- Casts play counts, listeners, and ranks to integers with null-safe coercion
- Deduplicates records keeping the most recent extraction per entity
- Normalises tag names to lowercase
- Overwrites Silver on every run — always a clean, current snapshot
- Adds `processed_at` metadata timestamp

### Gold — Business Layer (dbt)
Three analytical tables built with dbt on top of Silver:

**top_tracks** — tracks ranked by play count with engagement metrics
- `plays_per_listener` ratio
- `replay_category`: highly replayed / moderate replays / casual listen

**top_artists** — artists with data-driven popularity classification
- `avg_plays_per_listener` ratio
- `popularity_tier`: mainstream / popular / rising (percentile-based)

**genre_reach** — genre tags ranked by listener reach
- `taggings_per_listener` ratio
- `genre_tier`: mega genre / major genre / niche genre / micro genre

### Data Quality Tests (16 total)
- `not_null` and `unique` on all primary keys and name columns
- `accepted_values` on all categorical classification columns
- All 16 tests pass on every run

## Setup & Run

### Prerequisites
- Python 3.11 or 3.12
- Docker Desktop
- Last.fm API key (free at last.fm/api)

### Installation

```bash
git clone https://github.com/YOUR_USERNAME/music-lakehouse.git
cd music-lakehouse
pip install -r requirements.txt
```

### Configuration

Create a `.env` file in the project root:

```
LASTFM_API_KEY=your_api_key_here
LASTFM_SHARED_SECRET=your_shared_secret_here
POSTGRES_HOST=127.0.0.1
POSTGRES_PORT=5433
POSTGRES_DB=music_lakehouse
POSTGRES_USER=music_user
POSTGRES_PASSWORD=music_pass
```

### Running the Pipeline

```bash
# 1. Start PostgreSQL
docker-compose up -d

# 2. Extract raw data into Bronze Delta tables
python ingestion/extract.py

# 3. Clean and transform into Silver Delta tables
python pipeline/bronze_to_silver.py

# 4. Load Silver into PostgreSQL
python pipeline/silver_to_postgres.py

# 5. Build Gold models with dbt
cd dbt_project
dbt run --profiles-dir .

# 6. Run data quality tests
dbt test --profiles-dir .
```

## Key Concepts Demonstrated

- **Medallion Architecture** — Bronze/Silver/Gold separation of concerns
- **Delta Lake** — ACID transactions, schema evolution, time travel, append-only Bronze
- **Incremental design** — Bronze appends history, Silver overwrites clean state
- **dbt modelling** — staging views, mart tables, `ref()` lineage
- **Data quality testing** — automated dbt tests on nulls, uniqueness, accepted values
- **Dockerised infrastructure** — reproducible PostgreSQL environment