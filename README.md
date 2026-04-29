# Spotify Audio Features & Popularity Analysis

Analysis of Spotify track audio features and song popularity trends across genres and years (1990–2025).

## Project Structure

```
spotify_analysis/
├── data/               # Raw and processed data (gitignored)
├── notebooks/          # Exploratory analysis notebooks
├── src/                # Source code
│   └── collect_data.py # Data collection from Spotify API + S3 upload
├── .env                # API credentials (gitignored)
├── requirements.txt    # Python dependencies
└── README.md
```

## Setup

1. **Clone the repo and install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

2. **Configure credentials** — copy `.env.example` to `.env` and fill in your keys:
   ```bash
   cp .env.example .env
   ```
   Required:
   - `SPOTIFY_CLIENT_ID` / `SPOTIFY_CLIENT_SECRET` — from [Spotify Developer Dashboard](https://developer.spotify.com/dashboard)
   - `AWS_ACCESS_KEY_ID` / `AWS_SECRET_ACCESS_KEY` / `AWS_BUCKET_NAME` — for S3 storage

3. **Collect data**
   ```bash
   python src/collect_data.py
   ```
   This pulls tracks across 7 genres × 36 years, fetches audio features, and saves `data/spotify_tracks.csv` (also uploaded to S3).

## Data

Each row is a Spotify track with:
- **Metadata**: track name, artist, album, release year, genre, popularity score
- **Audio features**: danceability, energy, loudness, speechiness, acousticness, instrumentalness, liveness, valence, tempo, duration, key, mode, time signature

## Genres Covered

`pop`, `rock`, `hip-hop`, `electronic`, `house`, `r-n-b`, `indie`

## Tech Stack

- **Data collection**: `spotipy`, `python-dotenv`
- **Storage**: `boto3` (S3), `duckdb`
- **Analysis**: `pandas`, `numpy`, `scikit-learn`, `xgboost`
- **Visualization**: `plotly`, `seaborn`
- **App**: `streamlit`
