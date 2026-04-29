"""
Collect Spotify track metadata and audio features by genre and year,
save to CSV, and upload to S3.
"""

import os
import time
import logging
import pandas as pd
import boto3
import spotipy
from spotipy.oauth2 import SpotifyClientCredentials
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger(__name__)

GENRES = ["pop", "rock", "hip-hop", "electronic", "house", "r-n-b", "indie"]
YEARS = range(1990, 2026)
TRACKS_PER_QUERY = 50   # Spotify max per request
QUERIES_PER_GENRE_YEAR = 2  # 2 × 50 = 100 tracks per genre/year
OUTPUT_PATH = "data/spotify_tracks.csv"


def build_spotify_client() -> spotipy.Spotify:
    client_id = os.environ["SPOTIFY_CLIENT_ID"]
    client_secret = os.environ["SPOTIFY_CLIENT_SECRET"]
    auth = SpotifyClientCredentials(client_id=client_id, client_secret=client_secret)
    return spotipy.Spotify(auth_manager=auth)


def search_tracks(sp: spotipy.Spotify, genre: str, year: int) -> list[dict]:
    """Return raw track items for a genre/year combination."""
    tracks = []
    for offset in range(0, QUERIES_PER_GENRE_YEAR * TRACKS_PER_QUERY, TRACKS_PER_QUERY):
        query = f"genre:{genre} year:{year}"
        try:
            result = sp.search(q=query, type="track", limit=TRACKS_PER_QUERY, offset=offset)
            items = result.get("tracks", {}).get("items", [])
            if not items:
                break
            tracks.extend(items)
        except spotipy.SpotifyException as exc:
            log.warning("Search failed for genre=%s year=%d offset=%d: %s", genre, year, offset, exc)
            time.sleep(2)
    return tracks


def parse_track_metadata(item: dict, genre: str) -> dict:
    album = item.get("album", {})
    release_date = album.get("release_date", "")
    release_year = int(release_date[:4]) if release_date else None
    artists = ", ".join(a["name"] for a in item.get("artists", []))
    return {
        "track_id": item["id"],
        "track_name": item["name"],
        "artist": artists,
        "album": album.get("name"),
        "release_date": release_date,
        "release_year": release_year,
        "popularity": item.get("popularity"),
        "genre": genre,
        "explicit": item.get("explicit"),
        "duration_ms": item.get("duration_ms"),
    }


def fetch_audio_features(sp: spotipy.Spotify, track_ids: list[str]) -> dict[str, dict]:
    """Batch-fetch audio features; Spotify allows up to 100 IDs per call."""
    features_map: dict[str, dict] = {}
    batch_size = 100
    for i in range(0, len(track_ids), batch_size):
        batch = track_ids[i : i + batch_size]
        try:
            results = sp.audio_features(batch)
            for feat in results:
                if feat:
                    features_map[feat["id"]] = feat
        except spotipy.SpotifyException as exc:
            log.warning("Audio features fetch failed for batch starting at %d: %s", i, exc)
            time.sleep(2)
    return features_map


def collect_all_tracks(sp: spotipy.Spotify) -> pd.DataFrame:
    all_metadata: list[dict] = []
    all_track_ids: list[str] = []
    seen_ids: set[str] = set()

    total = len(GENRES) * len(list(YEARS))
    done = 0
    for genre in GENRES:
        for year in YEARS:
            items = search_tracks(sp, genre, year)
            for item in items:
                tid = item.get("id")
                if tid and tid not in seen_ids:
                    seen_ids.add(tid)
                    all_metadata.append(parse_track_metadata(item, genre))
                    all_track_ids.append(tid)
            done += 1
            if done % 50 == 0:
                log.info("Progress: %d/%d genre-year pairs processed", done, total)

    log.info("Collected %d unique tracks; fetching audio features...", len(all_track_ids))
    features_map = fetch_audio_features(sp, all_track_ids)

    audio_feature_keys = [
        "danceability", "energy", "key", "loudness", "mode", "speechiness",
        "acousticness", "instrumentalness", "liveness", "valence", "tempo",
        "time_signature",
    ]

    rows = []
    for meta in all_metadata:
        feat = features_map.get(meta["track_id"], {})
        row = {**meta, **{k: feat.get(k) for k in audio_feature_keys}}
        rows.append(row)

    return pd.DataFrame(rows)


def save_to_csv(df: pd.DataFrame, path: str) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    df.to_csv(path, index=False)
    log.info("Saved %d rows to %s", len(df), path)


def upload_to_s3(local_path: str) -> None:
    bucket = os.environ["AWS_BUCKET_NAME"]
    s3_key = os.path.basename(local_path)
    s3 = boto3.client(
        "s3",
        aws_access_key_id=os.environ["AWS_ACCESS_KEY_ID"],
        aws_secret_access_key=os.environ["AWS_SECRET_ACCESS_KEY"],
    )
    s3.upload_file(local_path, bucket, s3_key)
    log.info("Uploaded %s to s3://%s/%s", local_path, bucket, s3_key)


def main() -> None:
    log.info("Authenticating with Spotify...")
    sp = build_spotify_client()

    log.info("Collecting tracks for %d genres × %d years...", len(GENRES), len(list(YEARS)))
    df = collect_all_tracks(sp)

    save_to_csv(df, OUTPUT_PATH)
    upload_to_s3(OUTPUT_PATH)

    log.info("Done. Total tracks collected: %d", len(df))


if __name__ == "__main__":
    main()
