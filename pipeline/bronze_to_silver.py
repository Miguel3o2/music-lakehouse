"""
Silver Layer — Bronze to Silver Transformation
Reads raw Delta tables, cleans and types the data, writes clean Silver tables.

What this does per table:
  raw_tracks  -> silver_tracks  : drop dupes, cast types, strip whitespace
  raw_artists -> silver_artists : drop dupes, cast types, strip whitespace
  raw_tags    -> silver_tags    : drop dupes, cast types, normalise tag names
"""

import logging
from datetime import datetime, timezone
from pathlib import Path
import pandas as pd
from deltalake import DeltaTable, write_deltalake

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)
log = logging.getLogger(__name__)

BRONZE_PATH = Path(__file__).resolve().parents[1] / "data" / "bronze"
SILVER_PATH = Path(__file__).resolve().parents[1] / "data" / "silver"


def read_bronze(table_name: str) -> pd.DataFrame:
    path = str(BRONZE_PATH / table_name)
    dt   = DeltaTable(path)
    df   = dt.to_pandas()
    log.info(f"  Read {len(df)} rows from Bronze/{table_name}")
    return df


def write_to_silver(df: pd.DataFrame, table_name: str):
    SILVER_PATH.mkdir(parents=True, exist_ok=True)
    path = str(SILVER_PATH / table_name)
    write_deltalake(
        path,
        df,
        mode="overwrite",
        schema_mode="overwrite",
    )
    log.info(f"  Written {len(df)} rows to Silver/{table_name}")


def clean_tracks(df: pd.DataFrame) -> pd.DataFrame:
    log.info("Cleaning tracks...")
    str_cols = ["track_name", "artist_name", "artist_mbid", "url"]
    for col in str_cols:
        df[col] = df[col].astype(str).str.strip()
    df["play_count"] = pd.to_numeric(df["play_count"], errors="coerce").fillna(0).astype(int)
    df["listeners"]  = pd.to_numeric(df["listeners"],  errors="coerce").fillna(0).astype(int)
    df["rank"]       = pd.to_numeric(df["rank"],       errors="coerce").fillna(0).astype(int)
    df = df[df["track_name"].str.len() > 0]
    df = df[df["artist_name"].str.len() > 0]
    df = df.sort_values("extracted_at", ascending=False)
    df = df.drop_duplicates(subset=["track_name", "artist_name"], keep="first")
    df["processed_at"] = datetime.now(timezone.utc).isoformat()
    df = df.reset_index(drop=True)
    log.info(f"  Tracks after cleaning: {len(df)}")
    return df


def clean_artists(df: pd.DataFrame) -> pd.DataFrame:
    log.info("Cleaning artists...")
    str_cols = ["artist_name", "mbid", "url"]
    for col in str_cols:
        df[col] = df[col].astype(str).str.strip()
    df["play_count"] = pd.to_numeric(df["play_count"], errors="coerce").fillna(0).astype(int)
    df["listeners"]  = pd.to_numeric(df["listeners"],  errors="coerce").fillna(0).astype(int)
    df["rank"]       = pd.to_numeric(df["rank"],       errors="coerce").fillna(0).astype(int)
    df = df[df["artist_name"].str.len() > 0]
    df = df.sort_values("extracted_at", ascending=False)
    df = df.drop_duplicates(subset=["artist_name"], keep="first")
    df["processed_at"] = datetime.now(timezone.utc).isoformat()
    df = df.reset_index(drop=True)
    log.info(f"  Artists after cleaning: {len(df)}")
    return df


def clean_tags(df: pd.DataFrame) -> pd.DataFrame:
    log.info("Cleaning tags...")
    df["tag_name"] = df["tag_name"].astype(str).str.strip().str.lower()
    df["url"]      = df["url"].astype(str).str.strip()
    df["reach"]    = pd.to_numeric(df["reach"],    errors="coerce").fillna(0).astype(int)
    df["taggings"] = pd.to_numeric(df["taggings"], errors="coerce").fillna(0).astype(int)
    df["rank"]     = pd.to_numeric(df["rank"],     errors="coerce").fillna(0).astype(int)
    df = df[df["tag_name"].str.len() > 0]
    df = df.sort_values("extracted_at", ascending=False)
    df = df.drop_duplicates(subset=["tag_name"], keep="first")
    df["processed_at"] = datetime.now(timezone.utc).isoformat()
    df = df.reset_index(drop=True)
    log.info(f"  Tags after cleaning: {len(df)}")
    return df


def run():
    log.info("=== Silver Transformation Started ===")

    raw_tracks  = read_bronze("raw_tracks")
    raw_artists = read_bronze("raw_artists")
    raw_tags    = read_bronze("raw_tags")

    silver_tracks  = clean_tracks(raw_tracks)
    silver_artists = clean_artists(raw_artists)
    silver_tags    = clean_tags(raw_tags)

    write_to_silver(silver_tracks,  "silver_tracks")
    write_to_silver(silver_artists, "silver_artists")
    write_to_silver(silver_tags,    "silver_tags")

    log.info("=== Silver Transformation Complete ===")

    print("\n── Silver Layer Summary ──────────────────")
    print(f"  Tracks  : {len(silver_tracks):>4} rows")
    print(f"  Artists : {len(silver_artists):>4} rows")
    print(f"  Tags    : {len(silver_tags):>4} rows")
    print(f"\n  Sample track  : {silver_tracks.iloc[0]['track_name']} — {silver_tracks.iloc[0]['artist_name']}")
    print(f"  Sample artist : {silver_artists.iloc[0]['artist_name']} ({silver_artists.iloc[0]['listeners']:,} listeners)")
    print(f"  Sample tag    : {silver_tags.iloc[0]['tag_name']} (reach: {silver_tags.iloc[0]['reach']:,})")


if __name__ == "__main__":
    run()