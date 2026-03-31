"""
Silver → PostgreSQL Loader
Reads Silver Delta tables and loads them into PostgreSQL
so dbt can run Gold models on top of them.
"""

import os
import logging
from pathlib import Path
from dotenv import load_dotenv
import pandas as pd
from deltalake import DeltaTable
from sqlalchemy import create_engine, text

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)
log = logging.getLogger(__name__)

SILVER_PATH = Path(__file__).resolve().parents[1] / "data" / "silver"


def get_engine():
    host     = os.getenv("POSTGRES_HOST", "localhost")
    port     = os.getenv("POSTGRES_PORT", "5432")
    db       = os.getenv("POSTGRES_DB",   "music_lakehouse")
    user     = os.getenv("POSTGRES_USER", "music_user")
    password = os.getenv("POSTGRES_PASSWORD", "music_pass")
    url      = f"postgresql://{user}:{password}@{host}:{port}/{db}"
    return create_engine(url)


def load_silver_table(engine, table_name: str, pg_table: str):
    path = str(SILVER_PATH / table_name)
    dt   = DeltaTable(path)
    df   = dt.to_pandas()
    log.info(f"  Loaded {len(df)} rows from Silver/{table_name}")

    with engine.begin() as conn:
        conn.execute(text(f'DROP TABLE IF EXISTS silver."{pg_table}" CASCADE'))

    df.to_sql(
        pg_table,
        engine,
        schema="silver",
        if_exists="replace",
        index=False,
    )
    log.info(f"  Written to PostgreSQL: silver.{pg_table}")


def run():
    log.info("=== Silver → PostgreSQL Load Started ===")
    engine = get_engine()

    # Create silver schema if it doesn't exist
    with engine.begin() as conn:
        conn.execute(text("CREATE SCHEMA IF NOT EXISTS silver"))
        conn.execute(text("CREATE SCHEMA IF NOT EXISTS gold"))
    log.info("  Schemas ready: silver, gold")

    load_silver_table(engine, "silver_tracks",  "tracks")
    load_silver_table(engine, "silver_artists", "artists")
    load_silver_table(engine, "silver_tags",    "tags")

    log.info("=== Load Complete ===")
    log.info("  Ready for dbt gold models!")


if __name__ == "__main__":
    run()