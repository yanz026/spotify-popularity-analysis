from __future__ import annotations

import html
import math
from pathlib import Path

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = ROOT / "data" / "spotify_tracks.xlsx"
OUTPUT_DIR = ROOT / "results_analysis"
TABLE_DIR = OUTPUT_DIR / "tables"

AUDIO_FEATURES = [
    "danceability",
    "energy",
    "loudness",
    "speechiness",
    "acousticness",
    "instrumentalness",
    "liveness",
    "valence",
    "tempo",
    "duration_min",
]


def infer_broad_genre(text: object) -> str:
    genres = "" if pd.isna(text) else str(text).lower()
    checks = [
        ("Hip-Hop/Rap", ["hip hop", "rap", "trap", "drill"]),
        ("R&B/Soul/Funk", ["r&b", "soul", "funk", "neo soul"]),
        ("Electronic/Dance", ["electro", "edm", "house", "techno", "trance", "dance", "disco"]),
        ("Rock/Metal/Punk", ["rock", "metal", "punk", "grunge", "emo"]),
        ("Indie/Alternative", ["indie", "alternative", "alt "]),
        ("Pop", ["pop"]),
        ("Country/Folk", ["country", "folk", "americana", "bluegrass"]),
        ("Latin/Reggae", ["latin", "reggaeton", "reggae", "dancehall"]),
        ("Jazz/Classical", ["jazz", "classical", "orchestra", "piano"]),
    ]
    for label, tokens in checks:
        if any(token in genres for token in tokens):
            return label
    return "Other/Unclassified"


def market_count(value: object) -> float:
    if pd.isna(value):
        return np.nan
    value = str(value)
    if not value:
        return 0
    return len([part for part in value.split(";") if part])


def safe_corr(df: pd.DataFrame, cols: list[str], target: str = "popularity") -> pd.Series:
    rows = df[[target, *cols]].dropna()
    return rows.corr(numeric_only=True)[target].drop(target).sort_values(key=np.abs, ascending=False)


def fit_ols(df: pd.DataFrame, features: list[str], target: str = "popularity") -> tuple[pd.DataFrame, dict[str, float]]:
    data = df[[target, *features]].dropna().copy()
    train = data.sample(frac=0.8, random_state=42)
    test = data.drop(train.index)
    x_train = train[features].astype(float)
    x_test = test[features].astype(float)
    means = x_train.mean()
    stds = x_train.std(ddof=0).replace(0, 1)

    x_train_z = (x_train - means) / stds
    x_test_z = (x_test - means) / stds
    x_design = np.column_stack([np.ones(len(x_train_z)), x_train_z.to_numpy()])
    beta = np.linalg.lstsq(x_design, train[target].to_numpy(), rcond=None)[0]

    pred = np.column_stack([np.ones(len(x_test_z)), x_test_z.to_numpy()]) @ beta
    y = test[target].to_numpy()
    rmse = float(np.sqrt(np.mean((y - pred) ** 2)))
    r2 = float(1 - np.sum((y - pred) ** 2) / np.sum((y - y.mean()) ** 2))

    coefs = pd.DataFrame({"feature": ["intercept", *features], "coefficient": beta})
    metrics = {"test_rmse": rmse, "test_r2": r2, "n_train": len(train), "n_test": len(test)}
    return coefs, metrics


def fit_ols_metrics(df: pd.DataFrame, features: list[str], target: str = "popularity") -> dict[str, float]:
    _, metrics = fit_ols(df, features, target=target)
    return metrics


def era_comparison(df: pd.DataFrame, early_years: tuple[int, int], recent_years: tuple[int, int]) -> pd.DataFrame:
    early = df[df["year"].between(*early_years)]
    recent = df[df["year"].between(*recent_years)]
    rows = []
    for feature in ["popularity", *AUDIO_FEATURES, "explicit_int", "market_count"]:
        rows.append(
            {
                "feature": feature,
                f"{early_years[0]}_{early_years[1]}_avg": early[feature].mean(),
                f"{recent_years[0]}_{recent_years[1]}_avg": recent[feature].mean(),
                "change_recent_minus_early": recent[feature].mean() - early[feature].mean(),
            }
        )
    return pd.DataFrame(rows).sort_values("change_recent_minus_early", key=lambda s: s.abs(), ascending=False)


def top_decile_comparison(df: pd.DataFrame, score_col: str = "popularity") -> tuple[pd.DataFrame, float]:
    cutoff = float(df[score_col].quantile(0.9))
    top = df[df[score_col] >= cutoff]
    rest = df[df[score_col] < cutoff]
    rows = []
    for feature in ["year", *AUDIO_FEATURES, "explicit_int", "market_count", "log_followers"]:
        rows.append(
            {
                "feature": feature,
                "top_10pct_avg": top[feature].mean(),
                "other_90pct_avg": rest[feature].mean(),
                "difference": top[feature].mean() - rest[feature].mean(),
            }
        )
    return pd.DataFrame(rows).sort_values("difference", key=lambda s: s.abs(), ascending=False), cutoff


def model_comparison(df: pd.DataFrame, target: str = "popularity", include_year: bool = True) -> pd.DataFrame:
    context_features = ["market_count", "log_followers", "explicit_int"]
    if include_year:
        context_features.append("year")
    specs = [
        ("audio_features_only", AUDIO_FEATURES),
        ("context_only", context_features),
        ("audio_plus_context", AUDIO_FEATURES + context_features),
    ]
    rows = []
    for name, features in specs:
        metrics = fit_ols_metrics(df, features, target=target)
        rows.append(
            {
                "model": name,
                "features": len(features),
                "test_r2": metrics["test_r2"],
                "test_rmse": metrics["test_rmse"],
                "n_train": metrics["n_train"],
                "n_test": metrics["n_test"],
            }
        )
    return pd.DataFrame(rows).sort_values("test_r2", ascending=False)


def kmeans(values: np.ndarray, k: int = 4, max_iter: int = 100) -> np.ndarray:
    rng = np.random.default_rng(42)
    centroids = values[rng.choice(len(values), size=k, replace=False)]
    labels = np.zeros(len(values), dtype=int)
    for _ in range(max_iter):
        distances = ((values[:, None, :] - centroids[None, :, :]) ** 2).sum(axis=2)
        new_labels = distances.argmin(axis=1)
        if np.array_equal(labels, new_labels):
            break
        labels = new_labels
        for i in range(k):
            if np.any(labels == i):
                centroids[i] = values[labels == i].mean(axis=0)
    return labels


def svg_line_chart(points: pd.DataFrame, x_col: str, y_col: str, title: str, width: int = 920, height: int = 360) -> str:
    margin = {"left": 64, "right": 24, "top": 46, "bottom": 54}
    plot_w = width - margin["left"] - margin["right"]
    plot_h = height - margin["top"] - margin["bottom"]
    x = points[x_col].astype(float).to_numpy()
    y = points[y_col].astype(float).to_numpy()
    x_min, x_max = x.min(), x.max()
    y_min = math.floor(y.min() / 5) * 5
    y_max = math.ceil(y.max() / 5) * 5
    xs = margin["left"] + (x - x_min) / (x_max - x_min) * plot_w
    ys = margin["top"] + (y_max - y) / (y_max - y_min) * plot_h
    path = " ".join(f"{'M' if i == 0 else 'L'} {xs[i]:.1f} {ys[i]:.1f}" for i in range(len(xs)))
    tick_years = np.linspace(x_min, x_max, 6).round().astype(int)
    y_ticks = np.linspace(y_min, y_max, 5)
    grid = []
    for tick in y_ticks:
        yy = margin["top"] + (y_max - tick) / (y_max - y_min) * plot_h
        grid.append(f'<line x1="{margin["left"]}" x2="{width-margin["right"]}" y1="{yy:.1f}" y2="{yy:.1f}" stroke="#e5e7eb"/>')
        grid.append(f'<text x="{margin["left"]-12}" y="{yy+4:.1f}" text-anchor="end" font-size="12" fill="#475569">{tick:.0f}</text>')
    labels = []
    for tick in tick_years:
        xx = margin["left"] + (tick - x_min) / (x_max - x_min) * plot_w
        labels.append(f'<text x="{xx:.1f}" y="{height-20}" text-anchor="middle" font-size="12" fill="#475569">{tick}</text>')
    return f"""
<svg viewBox="0 0 {width} {height}" role="img" aria-label="{html.escape(title)}">
  <rect width="{width}" height="{height}" fill="#ffffff"/>
  <text x="{margin["left"]}" y="26" font-size="20" font-weight="700" fill="#0f172a">{html.escape(title)}</text>
  {''.join(grid)}
  <line x1="{margin["left"]}" x2="{margin["left"]}" y1="{margin["top"]}" y2="{height-margin["bottom"]}" stroke="#94a3b8"/>
  <line x1="{margin["left"]}" x2="{width-margin["right"]}" y1="{height-margin["bottom"]}" y2="{height-margin["bottom"]}" stroke="#94a3b8"/>
  <path d="{path}" fill="none" stroke="#2563eb" stroke-width="3"/>
  {''.join(f'<circle cx="{xs[i]:.1f}" cy="{ys[i]:.1f}" r="3.5" fill="#1d4ed8"/>' for i in range(len(xs)))}
  {''.join(labels)}
</svg>
"""


def svg_bar_chart(data: pd.DataFrame, label_col: str, value_col: str, title: str, width: int = 920, height: int = 430) -> str:
    data = data.copy()
    margin = {"left": 180, "right": 34, "top": 48, "bottom": 40}
    plot_w = width - margin["left"] - margin["right"]
    bar_h = (height - margin["top"] - margin["bottom"]) / len(data)
    max_value = float(data[value_col].max())
    bars = []
    for i, row in data.reset_index(drop=True).iterrows():
        y = margin["top"] + i * bar_h + 5
        bw = float(row[value_col]) / max_value * plot_w
        label = html.escape(str(row[label_col]))
        val = float(row[value_col])
        bars.append(f'<text x="{margin["left"]-12}" y="{y+bar_h/2+4:.1f}" text-anchor="end" font-size="13" fill="#334155">{label}</text>')
        bars.append(f'<rect x="{margin["left"]}" y="{y:.1f}" width="{bw:.1f}" height="{max(bar_h-10, 8):.1f}" fill="#14b8a6" rx="3"/>')
        bars.append(f'<text x="{margin["left"]+bw+8:.1f}" y="{y+bar_h/2+4:.1f}" font-size="12" fill="#0f172a">{val:.2f}</text>')
    return f"""
<svg viewBox="0 0 {width} {height}" role="img" aria-label="{html.escape(title)}">
  <rect width="{width}" height="{height}" fill="#ffffff"/>
  <text x="{margin["left"]}" y="28" font-size="20" font-weight="700" fill="#0f172a">{html.escape(title)}</text>
  {''.join(bars)}
</svg>
"""


def md_table(df: pd.DataFrame, max_rows: int = 12) -> str:
    view = df.head(max_rows).copy()
    for col in view.select_dtypes(include=[float]).columns:
        view[col] = view[col].map(lambda x: f"{x:.3f}" if pd.notna(x) else "")
    str_view = view.astype(str)
    headers = list(str_view.columns)
    rows = str_view.values.tolist()
    widths = [
        max(len(str(header)), *(len(row[i]) for row in rows)) if rows else len(str(header))
        for i, header in enumerate(headers)
    ]
    header_line = "| " + " | ".join(str(header).ljust(widths[i]) for i, header in enumerate(headers)) + " |"
    separator = "| " + " | ".join("-" * widths[i] for i in range(len(headers))) + " |"
    body = [
        "| " + " | ".join(str(row[i]).ljust(widths[i]) for i in range(len(headers))) + " |"
        for row in rows
    ]
    return "\n".join([header_line, separator, *body])


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    TABLE_DIR.mkdir(parents=True, exist_ok=True)

    raw = pd.read_excel(DATA_PATH)
    df = raw.drop(columns=[col for col in raw.columns if col.startswith("Unnamed:")]).copy()
    duplicate_count = int(df["track_id"].duplicated().sum())
    missing_audio_rows = int(df[AUDIO_FEATURES[:-1]].isna().any(axis=1).sum())

    df = df.drop_duplicates("track_id").copy()
    df["market_count"] = df["available_markets"].map(market_count)
    df["decade"] = (df["year"] // 10 * 10).astype(int).astype(str) + "s"
    df["broad_genre"] = df["artist_genres"].map(infer_broad_genre)
    df["log_followers"] = np.log1p(df["principal_artist_followers"])
    df["explicit_int"] = df["explicit"].astype(int)
    analysis_df = df.dropna(subset=AUDIO_FEATURES + ["popularity"]).copy()
    year_mean = analysis_df.groupby("year")["popularity"].transform("mean")
    year_std = analysis_df.groupby("year")["popularity"].transform("std").replace(0, np.nan)
    analysis_df["popularity_year_z"] = (analysis_df["popularity"] - year_mean) / year_std
    analysis_df["popularity_year_percentile"] = analysis_df.groupby("year")["popularity"].rank(pct=True)

    summary_metrics = pd.DataFrame(
        [
            ("source_rows", len(raw)),
            ("unique_tracks_analyzed", len(analysis_df)),
            ("duplicate_track_ids_removed", duplicate_count),
            ("rows_missing_audio_features", missing_audio_rows),
            ("year_min", int(df["year"].min())),
            ("year_max", int(df["year"].max())),
            ("mean_popularity", round(float(analysis_df["popularity"].mean()), 2)),
            ("median_popularity", round(float(analysis_df["popularity"].median()), 2)),
            ("explicit_share", round(float(analysis_df["explicit"].mean()), 4)),
        ],
        columns=["metric", "value"],
    )

    yearly = (
        analysis_df.groupby("year")
        .agg(
            tracks=("track_id", "count"),
            avg_popularity=("popularity", "mean"),
            median_popularity=("popularity", "median"),
            explicit_share=("explicit", "mean"),
            avg_danceability=("danceability", "mean"),
            avg_energy=("energy", "mean"),
            avg_acousticness=("acousticness", "mean"),
            avg_valence=("valence", "mean"),
            avg_tempo=("tempo", "mean"),
            avg_duration_min=("duration_min", "mean"),
        )
        .reset_index()
    )

    decade = (
        analysis_df.groupby("decade")
        .agg(
            tracks=("track_id", "count"),
            avg_popularity=("popularity", "mean"),
            explicit_share=("explicit", "mean"),
            avg_danceability=("danceability", "mean"),
            avg_energy=("energy", "mean"),
            avg_acousticness=("acousticness", "mean"),
            avg_instrumentalness=("instrumentalness", "mean"),
            avg_speechiness=("speechiness", "mean"),
            avg_valence=("valence", "mean"),
            avg_duration_min=("duration_min", "mean"),
        )
        .reset_index()
    )

    genre = (
        analysis_df.groupby("broad_genre")
        .agg(
            tracks=("track_id", "count"),
            avg_popularity=("popularity", "mean"),
            median_popularity=("popularity", "median"),
            explicit_share=("explicit", "mean"),
            avg_danceability=("danceability", "mean"),
            avg_energy=("energy", "mean"),
            avg_acousticness=("acousticness", "mean"),
            avg_speechiness=("speechiness", "mean"),
            avg_valence=("valence", "mean"),
        )
        .query("tracks >= 50")
        .sort_values("avg_popularity", ascending=False)
        .reset_index()
    )

    top_tracks = (
        analysis_df.sort_values(["popularity", "principal_artist_followers"], ascending=False)
        [["track_name", "principal_artist_name", "album_name", "year", "popularity", "broad_genre", "danceability", "energy", "valence"]]
        .head(25)
    )
    top_year_adjusted_tracks = (
        analysis_df.sort_values(["popularity_year_z", "popularity", "principal_artist_followers"], ascending=False)
        [[
            "track_name",
            "principal_artist_name",
            "album_name",
            "year",
            "popularity",
            "popularity_year_z",
            "popularity_year_percentile",
            "broad_genre",
            "danceability",
            "energy",
            "valence",
        ]]
        .head(25)
    )
    top_artists = (
        analysis_df.groupby("principal_artist_name")
        .agg(
            tracks=("track_id", "count"),
            avg_popularity=("popularity", "mean"),
            max_popularity=("popularity", "max"),
            followers=("principal_artist_followers", "max"),
        )
        .query("tracks >= 5")
        .sort_values(["avg_popularity", "max_popularity"], ascending=False)
        .head(25)
        .reset_index()
    )

    corr_features = AUDIO_FEATURES + ["market_count", "principal_artist_followers", "year", "explicit_int"]
    correlations = safe_corr(analysis_df, corr_features).reset_index()
    correlations.columns = ["feature", "correlation_with_popularity"]
    adjusted_corr_features = AUDIO_FEATURES + ["market_count", "principal_artist_followers", "explicit_int"]
    adjusted_correlations = safe_corr(analysis_df, adjusted_corr_features, target="popularity_year_z").reset_index()
    adjusted_correlations.columns = ["feature", "correlation_with_year_adjusted_popularity"]

    ols_features = AUDIO_FEATURES + ["market_count", "log_followers", "year", "explicit_int"]
    coefs, metrics = fit_ols(analysis_df, ols_features)
    model_compare = model_comparison(analysis_df)
    adjusted_ols_features = AUDIO_FEATURES + ["market_count", "log_followers", "explicit_int"]
    adjusted_coefs, adjusted_metrics = fit_ols(analysis_df, adjusted_ols_features, target="popularity_year_z")
    adjusted_model_compare = model_comparison(analysis_df, target="popularity_year_z", include_year=False)
    era_shift = era_comparison(analysis_df, (1986, 1995), (2014, 2023))
    top_decile, top_cutoff = top_decile_comparison(analysis_df)
    adjusted_top_decile, adjusted_top_cutoff = top_decile_comparison(analysis_df, score_col="popularity_year_z")
    explicit_by_decade = (
        analysis_df.groupby("decade")
        .agg(
            tracks=("track_id", "count"),
            explicit_share=("explicit", "mean"),
            avg_popularity=("popularity", "mean"),
            avg_speechiness=("speechiness", "mean"),
        )
        .reset_index()
    )
    genre_sound_signature = (
        analysis_df.groupby("broad_genre")
        .agg(
            tracks=("track_id", "count"),
            danceability=("danceability", "mean"),
            energy=("energy", "mean"),
            speechiness=("speechiness", "mean"),
            acousticness=("acousticness", "mean"),
            instrumentalness=("instrumentalness", "mean"),
            valence=("valence", "mean"),
            tempo=("tempo", "mean"),
            duration_min=("duration_min", "mean"),
            popularity=("popularity", "mean"),
        )
        .query("tracks >= 50")
        .reset_index()
    )

    cluster_features = ["danceability", "energy", "speechiness", "acousticness", "instrumentalness", "valence", "tempo", "duration_min"]
    cluster_input = analysis_df[cluster_features].copy()
    means = cluster_input.mean()
    stds = cluster_input.std(ddof=0).replace(0, 1)
    labels = kmeans(((cluster_input - means) / stds).to_numpy(), k=4)
    clustered = analysis_df.copy()
    clustered["cluster"] = labels
    cluster_summary = (
        clustered.groupby("cluster")
        .agg(
            tracks=("track_id", "count"),
            avg_popularity=("popularity", "mean"),
            explicit_share=("explicit", "mean"),
            danceability=("danceability", "mean"),
            energy=("energy", "mean"),
            speechiness=("speechiness", "mean"),
            acousticness=("acousticness", "mean"),
            instrumentalness=("instrumentalness", "mean"),
            valence=("valence", "mean"),
            tempo=("tempo", "mean"),
            duration_min=("duration_min", "mean"),
        )
        .reset_index()
        .sort_values("avg_popularity", ascending=False)
    )
    cluster_names = {}
    for _, row in cluster_summary.iterrows():
        profile = []
        if row["acousticness"] > analysis_df["acousticness"].median():
            profile.append("acoustic")
        if row["energy"] > analysis_df["energy"].median():
            profile.append("high-energy")
        if row["danceability"] > analysis_df["danceability"].median():
            profile.append("danceable")
        if row["speechiness"] > analysis_df["speechiness"].quantile(0.75):
            profile.append("spoken/rap")
        if row["instrumentalness"] > analysis_df["instrumentalness"].quantile(0.75):
            profile.append("instrumental")
        cluster_names[row["cluster"]] = ", ".join(profile[:3]) or "balanced"
    cluster_summary["profile_label"] = cluster_summary["cluster"].map(cluster_names)

    tables = {
        "summary_metrics.csv": summary_metrics,
        "yearly_summary.csv": yearly,
        "decade_summary.csv": decade,
        "broad_genre_summary.csv": genre,
        "top_tracks.csv": top_tracks,
        "top_year_adjusted_tracks.csv": top_year_adjusted_tracks,
        "top_artists.csv": top_artists,
        "feature_correlations.csv": correlations,
        "year_adjusted_feature_correlations.csv": adjusted_correlations,
        "linear_model_coefficients.csv": coefs,
        "year_adjusted_linear_model_coefficients.csv": adjusted_coefs,
        "cluster_summary.csv": cluster_summary,
        "model_comparison.csv": model_compare,
        "year_adjusted_model_comparison.csv": adjusted_model_compare,
        "era_shift_1986_1995_vs_2014_2023.csv": era_shift,
        "top_decile_vs_rest.csv": top_decile,
        "year_adjusted_top_decile_vs_rest.csv": adjusted_top_decile,
        "explicit_by_decade.csv": explicit_by_decade,
        "genre_sound_signature.csv": genre_sound_signature,
    }
    for name, table in tables.items():
        table.to_csv(TABLE_DIR / name, index=False)

    popularity_chart = svg_line_chart(yearly, "year", "avg_popularity", "Average popularity by release year")
    genre_chart = svg_bar_chart(genre.head(9), "broad_genre", "avg_popularity", "Average popularity by inferred broad genre")
    corr_for_chart = correlations.copy()
    corr_for_chart["absolute_correlation"] = corr_for_chart["correlation_with_popularity"].abs()
    corr_chart = svg_bar_chart(corr_for_chart.head(10), "feature", "absolute_correlation", "Strongest absolute feature correlations with popularity")
    explicit_chart = svg_line_chart(explicit_by_decade.assign(decade_num=explicit_by_decade["decade"].str[:4].astype(int)), "decade_num", "explicit_share", "Explicit-track share by decade")

    best_decade = decade.sort_values("avg_popularity", ascending=False).iloc[0]
    biggest_corr = correlations.iloc[0]
    top_genre = genre.iloc[0]
    explicit_pop = analysis_df.groupby("explicit")["popularity"].mean()
    explicit_delta = float(explicit_pop.get(True, np.nan) - explicit_pop.get(False, np.nan))
    biggest_era_shift = era_shift.iloc[0]
    biggest_sound_shift = era_shift[era_shift["feature"].isin(AUDIO_FEATURES)].iloc[0]
    top_gap = top_decile.iloc[0]
    adjusted_top_gap = adjusted_top_decile.iloc[0]
    audio_model = model_compare[model_compare["model"] == "audio_features_only"].iloc[0]
    context_model = model_compare[model_compare["model"] == "context_only"].iloc[0]
    adjusted_audio_model = adjusted_model_compare[adjusted_model_compare["model"] == "audio_features_only"].iloc[0]
    adjusted_context_model = adjusted_model_compare[adjusted_model_compare["model"] == "context_only"].iloc[0]
    adjusted_biggest_corr = adjusted_correlations.iloc[0]

    report_md = f"""# Spotify Audio Features & Popularity Analysis

Generated from `{DATA_PATH.relative_to(ROOT)}`.

## Executive summary

- Analyzed **{len(analysis_df):,} unique tracks** from **{int(df['year'].min())}-{int(df['year'].max())}** after removing **{duplicate_count:,} duplicate track IDs** and excluding **{missing_audio_rows} rows** with missing audio features.
- The typical track in this dataset has a Spotify popularity score of **{analysis_df['popularity'].median():.0f}**; the mean is **{analysis_df['popularity'].mean():.1f}**.
- The highest average popularity decade is **{best_decade['decade']}** at **{best_decade['avg_popularity']:.1f}**.
- The inferred broad genre with the highest average popularity among categories with at least 50 tracks is **{top_genre['broad_genre']}** at **{top_genre['avg_popularity']:.1f}**.
- Explicit tracks average **{explicit_delta:+.1f} popularity points** versus non-explicit tracks.
- Individual audio features only weakly explain popularity; the strongest absolute correlation is **{biggest_corr['feature']}** at **{biggest_corr['correlation_with_popularity']:.3f}**.
- A simple holdout linear model using audio features, year, market count, follower scale, and explicitness reached **R²={metrics['test_r2']:.3f}** and **RMSE={metrics['test_rmse']:.2f}** popularity points, suggesting artist/catalog context matters more than audio features alone.
- Important caveat: Spotify `popularity` is best interpreted as popularity at the time the data was downloaded, not popularity at the original release date. Because of that, I added year-adjusted popularity measures below.

## Definitions

- **market_count**: the number of Spotify markets listed in `available_markets`, meaning how many countries/regions a track is available in.
- **context_only model**: a simple model that uses only metadata/context variables, not audio features. In this report those variables are `market_count`, `log_followers`, `year`, and `explicit_int` for raw popularity. For year-adjusted popularity, `year` is removed because the target has already been normalized within year.
- **popularity_year_z**: a within-release-year popularity score. It is calculated as `(track popularity - average popularity for that year) / standard deviation for that year`. Positive values mean a track is more popular than the average track from the same release year.
- **popularity_year_percentile**: the track's popularity percentile within its release year.

### How year-adjusted popularity is calculated

For each release year, I calculate the average popularity and standard deviation of popularity among tracks from that same year. Then each track gets:

```text
popularity_year_z =
(track popularity - average popularity for that release year)
/
standard deviation of popularity for that release year
```

Interpretation:

- `0` means the track is about average for its release year.
- A positive value means the track is more popular than the average track from that year.
- A negative value means the track is less popular than the average track from that year.
- `+2` means roughly two standard deviations above that year's average.

`popularity_year_percentile` is a second year-adjusted measure that ranks a track within its release year from low to high. A value near `1.00` means the track is near the top of its release-year group in this dataset.

## Year-adjusted popularity

This section answers your concern directly: raw popularity favors recent songs because the popularity score reflects the data-download moment. To reduce that bias, I compare tracks against other tracks from the **same release year**.

For year-adjusted popularity, the strongest absolute correlation is **{adjusted_biggest_corr['feature']}** at **{adjusted_biggest_corr['correlation_with_year_adjusted_popularity']:.3f}**.

{md_table(adjusted_correlations, 12)}

### Top tracks relative to their release year

{md_table(top_year_adjusted_tracks, 15)}

### Top year-adjusted tracks versus the rest

I defined top year-adjusted tracks as the top 10% of `popularity_year_z`, starting at **{adjusted_top_cutoff:.3f}**. The biggest average gap is **{adjusted_top_gap['feature']}** at **{adjusted_top_gap['difference']:.3f}**.

{md_table(adjusted_top_decile, 12)}

### Year-adjusted model comparison

After normalizing popularity within release year, the context-only model still beats audio-only, but the gap is smaller. Audio-only R² is **{adjusted_audio_model['test_r2']:.3f}**; context-only R² is **{adjusted_context_model['test_r2']:.3f}**.

{md_table(adjusted_model_compare)}

## Additional questions explored

### 1. How has the sound changed over time?

I compared the earliest ten-year window, **1986-1995**, with the most recent ten-year window, **2014-2023**. The largest audio-feature shift is **{biggest_sound_shift['feature']}**, changing by **{biggest_sound_shift['change_recent_minus_early']:.3f}**. The largest overall shift in the comparison table is **{biggest_era_shift['feature']}**, changing by **{biggest_era_shift['change_recent_minus_early']:.3f}**.

{md_table(era_shift, 12)}

### 2. What separates top-popularity tracks from the rest?

I defined top-popularity tracks as the top 10% of popularity scores, which starts at **{top_cutoff:.0f}** in this dataset. The biggest top-vs-rest average gap is **{top_gap['feature']}** at **{top_gap['difference']:.3f}**.

{md_table(top_decile, 12)}

### 3. Are explicit tracks becoming more common?

{md_table(explicit_by_decade)}

### 4. Does context beat audio features for popularity?

The audio-only model is much weaker than the context-only model. Audio-only R² is **{audio_model['test_r2']:.3f}**, while context-only R² is **{context_model['test_r2']:.3f}**. This is one of the clearest findings: in this dataset, popularity is more tied to release year, artist follower scale, market availability, and explicitness than to audio features alone.

{md_table(model_compare)}

### 5. Do broad genre families have different sound signatures?

{md_table(genre_sound_signature, 12)}

## Data profile

{md_table(summary_metrics)}

## Popularity by year

Average popularity varies by release year, but the collection process appears to use a fairly fixed number of tracks per year. Treat year trends as dataset composition trends rather than complete Spotify market history.

## Broad genre summary

Broad genre is inferred from Spotify artist genre text, not from a hand-labeled track genre field.

{md_table(genre)}

## Top tracks

{md_table(top_tracks, 15)}

## Feature relationships

{md_table(correlations, 12)}

## Audio clusters

The clusters are based only on standardized audio features. They summarize sound profiles, not genre labels.

{md_table(cluster_summary)}

## Model check

The linear model is intentionally simple and interpretable. Coefficients are popularity-point changes per one standard deviation increase in each feature, except the intercept.

{md_table(coefs.sort_values('coefficient', key=lambda s: s.abs(), ascending=False), 15)}

## Output tables

Detailed CSV tables are in `results_analysis/tables/`.
"""

    report_html = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Spotify Audio Features & Popularity Analysis</title>
  <style>
    body {{ margin: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; color: #0f172a; background: #f8fafc; }}
    main {{ max-width: 1080px; margin: 0 auto; padding: 40px 24px 64px; }}
    h1 {{ font-size: 34px; margin: 0 0 8px; }}
    h2 {{ margin-top: 34px; font-size: 22px; }}
    p, li {{ line-height: 1.55; }}
    .panel {{ background: white; border: 1px solid #e2e8f0; border-radius: 8px; padding: 22px; margin: 18px 0; box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04); }}
    .kpis {{ display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 12px; }}
    .kpi {{ background: #fff; border: 1px solid #e2e8f0; border-radius: 8px; padding: 14px; }}
    .kpi b {{ display: block; font-size: 24px; margin-bottom: 4px; }}
    .kpi span {{ color: #475569; font-size: 13px; }}
    table {{ border-collapse: collapse; width: 100%; font-size: 14px; }}
    th, td {{ border-bottom: 1px solid #e2e8f0; padding: 8px 10px; text-align: left; vertical-align: top; }}
    th {{ background: #f1f5f9; }}
    svg {{ width: 100%; height: auto; display: block; }}
    @media (max-width: 760px) {{ .kpis {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }} }}
  </style>
</head>
<body>
<main>
  <h1>Spotify Audio Features & Popularity Analysis</h1>
  <p>Generated from <code>{html.escape(str(DATA_PATH.relative_to(ROOT)))}</code>.</p>
  <section class="kpis">
    <div class="kpi"><b>{len(analysis_df):,}</b><span>unique tracks analyzed</span></div>
    <div class="kpi"><b>{int(df['year'].min())}-{int(df['year'].max())}</b><span>release year range</span></div>
    <div class="kpi"><b>{analysis_df['popularity'].mean():.1f}</b><span>mean popularity</span></div>
    <div class="kpi"><b>{metrics['test_r2']:.3f}</b><span>linear model holdout R²</span></div>
  </section>
  <section class="panel">
    <h2>Executive summary</h2>
    <ul>
      <li>Removed {duplicate_count:,} duplicate track IDs and excluded {missing_audio_rows} rows with missing audio features.</li>
      <li>{best_decade['decade']} has the highest average popularity ({best_decade['avg_popularity']:.1f}).</li>
      <li>{top_genre['broad_genre']} is the strongest inferred broad genre by average popularity among categories with at least 50 tracks ({top_genre['avg_popularity']:.1f}).</li>
      <li>Explicit tracks average {explicit_delta:+.1f} popularity points versus non-explicit tracks.</li>
      <li>Audio features have weak standalone relationships with popularity; the strongest absolute correlation is {html.escape(str(biggest_corr['feature']))} ({biggest_corr['correlation_with_popularity']:.3f}).</li>
      <li>Spotify popularity should be read as popularity at data-download time, so I added year-adjusted popularity measures for fairer within-year comparisons.</li>
    </ul>
  </section>
  <section class="panel">
    <h2>Definitions</h2>
    <table>
      <tr><th>Term</th><th>Definition</th></tr>
      <tr><td>market_count</td><td>Number of Spotify countries/regions where the track is available, counted from <code>available_markets</code>.</td></tr>
      <tr><td>context_only model</td><td>Metadata-only model. For raw popularity it uses <code>market_count</code>, <code>log_followers</code>, <code>year</code>, and <code>explicit_int</code>; for year-adjusted popularity, <code>year</code> is removed.</td></tr>
      <tr><td>popularity_year_z</td><td>Popularity normalized within release year: track popularity minus that year's mean, divided by that year's standard deviation.</td></tr>
      <tr><td>popularity_year_percentile</td><td>Track's popularity percentile among tracks from the same release year.</td></tr>
    </table>
    <h3>How year-adjusted popularity is calculated</h3>
    <p>For each release year, I calculate that year's average popularity and popularity standard deviation. Then each track gets:</p>
    <pre><code>popularity_year_z =
(track popularity - average popularity for that release year)
/
standard deviation of popularity for that release year</code></pre>
    <p>A score of 0 means about average for that release year. Positive means above the release-year average; negative means below it. A score of +2 means roughly two standard deviations above that year's average. <code>popularity_year_percentile</code> ranks each track within its release year, where values near 1.00 are near the top of that year's group.</p>
  </section>
  <section class="panel">
    <h2>Year-adjusted popularity</h2>
    <p>For year-adjusted popularity, the strongest absolute correlation is <b>{html.escape(str(adjusted_biggest_corr['feature']))}</b> at <b>{adjusted_biggest_corr['correlation_with_year_adjusted_popularity']:.3f}</b>.</p>
    <h3>Top tracks relative to release year</h3>
    {top_year_adjusted_tracks.head(15).to_html(index=False, classes="data", border=0)}
    <h3>Top year-adjusted tracks versus the rest</h3>
    <p>The top 10% cutoff for <code>popularity_year_z</code> is <b>{adjusted_top_cutoff:.3f}</b>. The biggest average gap is <b>{html.escape(str(adjusted_top_gap['feature']))}</b>.</p>
    {adjusted_top_decile.head(12).to_html(index=False, classes="data", border=0)}
    <h3>Year-adjusted model comparison</h3>
    <p>Audio-only R² is <b>{adjusted_audio_model['test_r2']:.3f}</b>; context-only R² is <b>{adjusted_context_model['test_r2']:.3f}</b>.</p>
    {adjusted_model_compare.to_html(index=False, classes="data", border=0)}
  </section>
  <section class="panel">{popularity_chart}</section>
  <section class="panel">{explicit_chart}</section>
  <section class="panel">{genre_chart}</section>
  <section class="panel">{corr_chart}</section>
  <section class="panel">
    <h2>Additional questions explored</h2>
    <h3>How has the sound changed?</h3>
    <p>The largest audio-feature shift between 1986-1995 and 2014-2023 is <b>{html.escape(str(biggest_sound_shift['feature']))}</b>, changing by <b>{biggest_sound_shift['change_recent_minus_early']:.3f}</b>. The largest overall shift is <b>{html.escape(str(biggest_era_shift['feature']))}</b>.</p>
    {era_shift.head(12).to_html(index=False, classes="data", border=0)}
    <h3>What separates top-popularity tracks?</h3>
    <p>The top 10% popularity cutoff is <b>{top_cutoff:.0f}</b>. The largest top-vs-rest gap is <b>{html.escape(str(top_gap['feature']))}</b>.</p>
    {top_decile.head(12).to_html(index=False, classes="data", border=0)}
    <h3>Does context beat audio?</h3>
    <p>Audio-only R² is <b>{audio_model['test_r2']:.3f}</b>; context-only R² is <b>{context_model['test_r2']:.3f}</b>.</p>
    {model_compare.to_html(index=False, classes="data", border=0)}
  </section>
  <section class="panel">
    <h2>Top tracks</h2>
    {top_tracks.head(15).to_html(index=False, classes="data", border=0)}
  </section>
  <section class="panel">
    <h2>Audio clusters</h2>
    {cluster_summary.to_html(index=False, classes="data", border=0)}
  </section>
  <section class="panel">
    <h2>Detailed tables</h2>
    <p>CSV outputs are saved in <code>results_analysis/tables/</code>.</p>
  </section>
</main>
</body>
</html>
"""

    (OUTPUT_DIR / "spotify_analysis_report.md").write_text(report_md, encoding="utf-8")
    (OUTPUT_DIR / "spotify_analysis_report.html").write_text(report_html, encoding="utf-8")
    analysis_df.to_csv(OUTPUT_DIR / "spotify_tracks_cleaned.csv", index=False)
    print(f"Wrote report and tables to {OUTPUT_DIR}")
    print(f"Rows analyzed: {len(analysis_df):,}")
    print(f"Holdout R2: {metrics['test_r2']:.3f}; RMSE: {metrics['test_rmse']:.2f}")


if __name__ == "__main__":
    main()
