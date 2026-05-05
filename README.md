# Spotify Audio Features & Popularity Analysis

This project analyzes Spotify track metadata, audio features, and collection-time popularity scores. The main analysis explores how track sound and context relate to popularity, with special care around the fact that Spotify `popularity` reflects popularity when the data was downloaded, not popularity at the original release date.

## Project Structure

```text
spotify_analysis/
├── data/                    # Raw dataset, local only and gitignored
├── notebooks/               # Exploratory notebooks, local only and gitignored
├── results_analysis/        # Generated reports, cleaned data, and summary tables
├── scripts/
│   └── analyze_spotify.py   # Reproducible analysis pipeline
├── src/
│   └── collect_data.py      # Spotify API collection script
├── .env.example             # Example Spotify credentials
├── requirements.txt
└── README.md
```

## Current Results

Open the generated report:

- [HTML report](results_analysis/spotify_analysis_report.html)
- [Markdown report](results_analysis/spotify_analysis_report.md)

Detailed CSV outputs are in [`results_analysis/tables/`](results_analysis/tables/).

## Main Questions

The analysis currently answers:

- What does the dataset contain, and how clean is it?
- How have audio features changed over time?
- Are explicit tracks becoming more common?
- Which tracks are most popular relative to other tracks from the same release year?
- Do audio features or context variables explain popularity better?
- Do broad artist-genre families have distinct sound signatures?

## Key Findings

- Raw popularity is strongly affected by recency because Spotify popularity is measured at data-download time.
- After adjusting popularity within release year, audio features explain very little by themselves.
- Context variables such as market availability and artist follower scale explain more than audio features, even after year adjustment.
- Explicit-track share rises sharply by decade in this dataset.
- Recent tracks are shorter and louder on average than older tracks.

## Important Definitions

- `market_count`: number of Spotify markets in `available_markets`, used as a proxy for global availability.
- `context_only` model: a model using metadata/context variables instead of audio features. For raw popularity it uses `market_count`, `log_followers`, `year`, and `explicit_int`; for year-adjusted popularity, `year` is removed.
- `popularity_year_z`: within-year popularity z-score:

```text
(track popularity - average popularity for that release year)
/
standard deviation of popularity for that release year
```

- `popularity_year_percentile`: percentile rank of a track within its release year.

## Reproduce the Analysis

1. Install dependencies:

```bash
pip install -r requirements.txt
```

2. Place the source workbook at:

```text
data/spotify_tracks.xlsx
```

3. Run the analysis:

```bash
python scripts/analyze_spotify.py
```

The script writes refreshed outputs to `results_analysis/`.

## Data Collection

To collect new data from Spotify, copy `.env.example` to `.env` and add:

```text
SPOTIFY_CLIENT_ID=...
SPOTIFY_CLIENT_SECRET=...
```

Then run:

```bash
python src/collect_data.py
```

The raw `data/` folder is gitignored so API-collected data is not committed by default.

## GitHub Notes

The repository is set up to commit the analysis code, README, and generated reports/tables. Raw data, notebooks, credentials, OS files, cache files, and local scratch outputs are ignored.
