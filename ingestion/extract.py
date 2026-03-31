"""
Bronze Layer — Last.fm Data Extraction
Pulls raw data from Last.fm API and saves as Delta Lake tables.

Tables produced:
  - raw_tracks  : global top 100 tracks (name, artist, play count, listeners)
  - raw_artists : global top 100 artists (name, play count, listeners)
  - raw_tags    : global top 100 tags / genres (name, reach, taggings count)
"""

import os
import logging
import requests
from datetime import datetime, timezone
from pathlib import Path
from dotenv import load_dotenv
import pandas as pd
from deltalake import write_deltalake

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)
log = logging.getLogger(__name__)

BRONZE_PATH = Path(__file__).resolve().parents[1] / "data" / "bronze"
LASTFM_BASE  = "https://ws.audioscrobbler.com/2.0/"


def get_api_key() -> str:
    key = os.getenv("LASTFM_API_KEY")
    if not key:
        raise ValueError("Missing LASTFM_API_KEY in .env")
    return key


def lastfm_get(method: str, api_key: str, **params) -> dict:
    response = requests.get(LASTFM_BASE, params={
        "method":  method,
        "api_key": api_key,
        "format":  "json",
        "limit":   100,
        **params,
    })
    response.raise_for_status()
    return response.json()


def extract_top_tracks(api_key: str) -> list[dict]:
    log.info("Extracting top tracks...")
    data = lastfm_get("chart.getTopTracks", api_key)
    tracks = []
    for i, t in enumerate(data["tracks"]["track"], start=1):
        tracks.append({
            "rank":         i,
            "track_name":   t["name"],
            "artist_name":  t["artist"]["name"],
            "artist_mbid":  t["artist"].get("mbid", ""),
            "play_count":   int(t.get("playcount", 0)),
            "listeners":    int(t.get("listeners", 0)),
            "url":          t.get("url", ""),
            "extracted_at": datetime.now(timezone.utc).isoformat(),
        })
    log.info(f"  Extracted {len(tracks)} tracks")
    return tracks


def extract_top_artists(api_key: str) -> list[dict]:
    log.info("Extracting top artists...")
    data = lastfm_get("chart.getTopArtists", api_key)
    artists = []
    for i, a in enumerate(data["artists"]["artist"], start=1):
        artists.append({
            "rank":         i,
            "artist_name":  a["name"],
            "mbid":         a.get("mbid", ""),
            "play_count":   int(a.get("playcount", 0)),
            "listeners":    int(a.get("listeners", 0)),
            "url":          a.get("url", ""),
            "extracted_at": datetime.now(timezone.utc).isoformat(),
        })
    log.info(f"  Extracted {len(artists)} artists")
    return artists


def extract_top_tags(api_key: str) -> list[dict]:
    log.info("Extracting top tags...")
    data = lastfm_get("chart.getTopTags", api_key)
    tags = []
    for i, t in enumerate(data["tags"]["tag"], start=1):
        tags.append({
            "rank":         i,
            "tag_name":     t["name"],
            "reach":        int(t.get("reach", 0)),
            "taggings":     int(t.get("taggings", 0)),
            "url":          t.get("url", ""),
            "extracted_at": datetime.now(timezone.utc).isoformat(),
        })
    log.info(f"  Extracted {len(tags)} tags")
    return tags


def write_to_bronze(data: list[dict], table_name: str):
    if not data:
        log.warning(f"  No data for {table_name}, skipping.")
        return
    path = str(BRONZE_PATH / table_name)
    df   = pd.DataFrame(data)
    write_deltalake(
        path,
        df,
        mode="append",
        schema_mode="merge",
    )
    log.info(f"  Written {len(df)} rows to Bronze/{table_name}")


def run():
    log.info("=== Bronze Extraction Started ===")
    BRONZE_PATH.mkdir(parents=True, exist_ok=True)

    api_key = get_api_key()

    tracks  = extract_top_tracks(api_key)
    artists = extract_top_artists(api_key)
    tags    = extract_top_tags(api_key)

    write_to_bronze(tracks,  "raw_tracks")
    write_to_bronze(artists, "raw_artists")
    write_to_bronze(tags,    "raw_tags")

    log.info("=== Bronze Extraction Complete ===")
    log.info(f"  Data written to: {BRONZE_PATH}")


if __name__ == "__main__":
    run()