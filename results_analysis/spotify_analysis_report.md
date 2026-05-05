# Spotify Audio Features & Popularity Analysis

Generated from `data/spotify_tracks.xlsx`.

## Executive summary

- Analyzed **11,145 unique tracks** from **1986-2023** after removing **300 duplicate track IDs** and excluding **5 rows** with missing audio features.
- The typical track in this dataset has a Spotify popularity score of **68**; the mean is **68.2**.
- The highest average popularity decade is **2020s** at **80.1**.
- The inferred broad genre with the highest average popularity among categories with at least 50 tracks is **Indie/Alternative** at **73.0**.
- Explicit tracks average **+4.1 popularity points** versus non-explicit tracks.
- Individual audio features only weakly explain popularity; the strongest absolute correlation is **year** at **0.667**.
- A simple holdout linear model using audio features, year, market count, follower scale, and explicitness reached **R²=0.532** and **RMSE=6.38** popularity points, suggesting artist/catalog context matters more than audio features alone.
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

For year-adjusted popularity, the strongest absolute correlation is **market_count** at **0.208**.

| feature                    | correlation_with_year_adjusted_popularity |
| -------------------------- | ----------------------------------------- |
| market_count               | 0.208                                     |
| principal_artist_followers | 0.183                                     |
| loudness                   | 0.067                                     |
| speechiness                | -0.061                                    |
| energy                     | 0.038                                     |
| duration_min               | 0.033                                     |
| danceability               | 0.032                                     |
| explicit_int               | -0.029                                    |
| liveness                   | -0.023                                    |
| instrumentalness           | -0.021                                    |
| tempo                      | -0.019                                    |
| acousticness               | -0.016                                    |

### Top tracks relative to their release year

| track_name          | principal_artist_name | album_name                             | year | popularity | popularity_year_z | popularity_year_percentile | broad_genre     | danceability | energy | valence |
| ------------------- | --------------------- | -------------------------------------- | ---- | ---------- | ----------------- | -------------------------- | --------------- | ------------ | ------ | ------- |
| Cruel Summer        | Taylor Swift          | Lover                                  | 2019 | 100        | 4.350             | 1.000                      | Pop             | 0.552        | 0.702  | 0.564   |
| Gangsta's Paradise  | Coolio                | Gangsta's Paradise                     | 1995 | 88         | 3.579             | 1.000                      | Hip-Hop/Rap     | 0.647        | 0.514  | 0.386   |
| Mockingbird         | Eminem                | Encore (Deluxe Version)                | 2004 | 90         | 3.480             | 1.000                      | Hip-Hop/Rap     | 0.637        | 0.678  | 0.254   |
| Thunderstruck       | AC/DC                 | The Razors Edge                        | 1990 | 86         | 3.470             | 1.000                      | Rock/Metal/Punk | 0.502        | 0.890  | 0.259   |
| Yellow              | Coldplay              | Parachutes                             | 2000 | 91         | 3.436             | 1.000                      | Pop             | 0.429        | 0.661  | 0.285   |
| Creep               | Radiohead             | Pablo Honey                            | 1993 | 89         | 3.372             | 1.000                      | Rock/Metal/Punk | 0.515        | 0.430  | 0.104   |
| Without Me          | Eminem                | The Eminem Show                        | 2002 | 90         | 3.345             | 1.000                      | Hip-Hop/Rap     | 0.908        | 0.669  | 0.662   |
| I Wanna Be Yours    | Arctic Monkeys        | AM                                     | 2013 | 94         | 3.337             | 1.000                      | Rock/Metal/Punk | 0.464        | 0.417  | 0.479   |
| Iris                | The Goo Goo Dolls     | Dizzy up the Girl                      | 1998 | 87         | 3.302             | 1.000                      | Rock/Metal/Punk | 0.315        | 0.715  | 0.497   |
| august              | Taylor Swift          | folklore                               | 2020 | 93         | 3.282             | 1.000                      | Pop             | 0.532        | 0.623  | 0.403   |
| Livin' On A Prayer  | Bon Jovi              | Slippery When Wet                      | 1986 | 87         | 3.239             | 1.000                      | Rock/Metal/Punk | 0.532        | 0.887  | 0.795   |
| Sweet Child O' Mine | Guns N' Roses         | Appetite For Destruction               | 1987 | 88         | 3.227             | 1.000                      | Rock/Metal/Punk | 0.446        | 0.952  | 0.624   |
| It Was A Good Day   | Ice Cube              | The Predator                           | 1992 | 84         | 3.190             | 1.000                      | Hip-Hop/Rap     | 0.798        | 0.744  | 0.794   |
| Numb                | Linkin Park           | Meteora                                | 2003 | 87         | 3.162             | 1.000                      | Hip-Hop/Rap     | 0.496        | 0.863  | 0.243   |
| Losing My Religion  | R.E.M.                | Out Of Time (25th Anniversary Edition) | 1991 | 86         | 3.146             | 1.000                      | Rock/Metal/Punk | 0.666        | 0.855  | 0.803   |

### Top year-adjusted tracks versus the rest

I defined top year-adjusted tracks as the top 10% of `popularity_year_z`, starting at **1.416**. The biggest average gap is **market_count** at **19.451**.

| feature          | top_10pct_avg | other_90pct_avg | difference |
| ---------------- | ------------- | --------------- | ---------- |
| market_count     | 175.771       | 156.320         | 19.451     |
| tempo            | 118.864       | 121.318         | -2.454     |
| log_followers    | 15.686        | 14.710          | 0.976      |
| loudness         | -6.892        | -7.539          | 0.647      |
| year             | 2004.759      | 2004.613        | 0.146      |
| duration_min     | 3.925         | 3.800           | 0.125      |
| acousticness     | 0.192         | 0.229           | -0.037     |
| energy           | 0.682         | 0.650           | 0.031      |
| explicit_int     | 0.228         | 0.249           | -0.021     |
| instrumentalness | 0.031         | 0.046           | -0.015     |
| speechiness      | 0.078         | 0.090           | -0.012     |
| liveness         | 0.174         | 0.184           | -0.010     |

### Year-adjusted model comparison

After normalizing popularity within release year, the context-only model still beats audio-only, but the gap is smaller. Audio-only R² is **0.007**; context-only R² is **0.128**.

| model               | features | test_r2 | test_rmse | n_train | n_test |
| ------------------- | -------- | ------- | --------- | ------- | ------ |
| audio_plus_context  | 13       | 0.133   | 0.926     | 8914    | 2229   |
| context_only        | 3        | 0.128   | 0.929     | 8914    | 2229   |
| audio_features_only | 10       | 0.007   | 1.002     | 8916    | 2229   |

## Additional questions explored

### 1. How has the sound changed over time?

I compared the earliest ten-year window, **1986-1995**, with the most recent ten-year window, **2014-2023**. The largest audio-feature shift is **loudness**, changing by **2.690**. The largest overall shift in the comparison table is **market_count**, changing by **16.639**.

| feature          | 1986_1995_avg | 2014_2023_avg | change_recent_minus_early |
| ---------------- | ------------- | ------------- | ------------------------- |
| market_count     | 156.854       | 173.493       | 16.639                    |
| popularity       | 61.070        | 77.136        | 16.066                    |
| loudness         | -9.737        | -7.047        | 2.690                     |
| tempo            | 120.108       | 122.227       | 2.119                     |
| duration_min     | 4.118         | 3.405         | -0.713                    |
| explicit_int     | 0.089         | 0.438         | 0.349                     |
| valence          | 0.581         | 0.455         | -0.127                    |
| danceability     | 0.586         | 0.641         | 0.055                     |
| speechiness      | 0.066         | 0.106         | 0.040                     |
| instrumentalness | 0.066         | 0.031         | -0.036                    |
| acousticness     | 0.242         | 0.262         | 0.020                     |
| energy           | 0.626         | 0.606         | -0.020                    |

### 2. What separates top-popularity tracks from the rest?

I defined top-popularity tracks as the top 10% of popularity scores, which starts at **81** in this dataset. The biggest top-vs-rest average gap is **market_count** at **24.435**.

| feature          | top_10pct_avg | other_90pct_avg | difference |
| ---------------- | ------------- | --------------- | ---------- |
| market_count     | 180.199       | 155.764         | 24.435     |
| year             | 2016.194      | 2003.303        | 12.891     |
| log_followers    | 16.105        | 14.659          | 1.446      |
| loudness         | -6.607        | -7.573          | 0.967      |
| tempo            | 120.481       | 121.139         | -0.658     |
| duration_min     | 3.524         | 3.846           | -0.322     |
| explicit_int     | 0.373         | 0.233           | 0.140      |
| valence          | 0.486         | 0.544           | -0.058     |
| danceability     | 0.642         | 0.609           | 0.033      |
| liveness         | 0.170         | 0.185           | -0.015     |
| energy           | 0.640         | 0.655           | -0.015     |
| instrumentalness | 0.032         | 0.046           | -0.015     |

### 3. Are explicit tracks becoming more common?

| decade | tracks | explicit_share | avg_popularity | avg_speechiness |
| ------ | ------ | -------------- | -------------- | --------------- |
| 1980s  | 1200   | 0.041          | 58.671         | 0.063           |
| 1990s  | 2800   | 0.166          | 63.490         | 0.078           |
| 2000s  | 2999   | 0.210          | 66.877         | 0.091           |
| 2010s  | 2998   | 0.352          | 73.211         | 0.100           |
| 2020s  | 1148   | 0.480          | 80.140         | 0.103           |

### 4. Does context beat audio features for popularity?

The audio-only model is much weaker than the context-only model. Audio-only R² is **0.168**, while context-only R² is **0.529**. This is one of the clearest findings: in this dataset, popularity is more tied to release year, artist follower scale, market availability, and explicitness than to audio features alone.

| model               | features | test_r2 | test_rmse | n_train | n_test |
| ------------------- | -------- | ------- | --------- | ------- | ------ |
| audio_plus_context  | 14       | 0.532   | 6.378     | 8914    | 2229   |
| context_only        | 4        | 0.529   | 6.401     | 8914    | 2229   |
| audio_features_only | 10       | 0.168   | 8.543     | 8916    | 2229   |

### 5. Do broad genre families have different sound signatures?

| broad_genre        | tracks | danceability | energy | speechiness | acousticness | instrumentalness | valence | tempo   | duration_min | popularity |
| ------------------ | ------ | ------------ | ------ | ----------- | ------------ | ---------------- | ------- | ------- | ------------ | ---------- |
| Country/Folk       | 647    | 0.598        | 0.650  | 0.037       | 0.267        | 0.003            | 0.569   | 124.443 | 3.569        | 64.790     |
| Electronic/Dance   | 846    | 0.657        | 0.710  | 0.067       | 0.167        | 0.083            | 0.574   | 120.860 | 3.898        | 70.316     |
| Hip-Hop/Rap        | 2871   | 0.698        | 0.671  | 0.176       | 0.158        | 0.018            | 0.515   | 118.122 | 3.801        | 70.535     |
| Indie/Alternative  | 348    | 0.560        | 0.541  | 0.054       | 0.408        | 0.093            | 0.442   | 118.933 | 3.434        | 72.957     |
| Jazz/Classical     | 88     | 0.361        | 0.192  | 0.053       | 0.798        | 0.649            | 0.262   | 100.573 | 3.418        | 61.443     |
| Latin/Reggae       | 68     | 0.722        | 0.600  | 0.102       | 0.249        | 0.017            | 0.668   | 115.815 | 3.950        | 67.382     |
| Other/Unclassified | 1228   | 0.635        | 0.557  | 0.063       | 0.394        | 0.048            | 0.670   | 121.149 | 3.395        | 66.366     |
| Pop                | 1317   | 0.595        | 0.602  | 0.057       | 0.307        | 0.028            | 0.498   | 121.771 | 3.734        | 72.572     |
| R&B/Soul/Funk      | 792    | 0.653        | 0.585  | 0.079       | 0.241        | 0.024            | 0.545   | 114.983 | 4.264        | 65.678     |
| Rock/Metal/Punk    | 2940   | 0.518        | 0.730  | 0.053       | 0.147        | 0.059            | 0.519   | 125.553 | 3.996        | 65.254     |

## Data profile

| metric                      | value     |
| --------------------------- | --------- |
| source_rows                 | 11450.000 |
| unique_tracks_analyzed      | 11145.000 |
| duplicate_track_ids_removed | 300.000   |
| rows_missing_audio_features | 5.000     |
| year_min                    | 1986.000  |
| year_max                    | 2023.000  |
| mean_popularity             | 68.210    |
| median_popularity           | 68.000    |
| explicit_share              | 0.247     |

## Popularity by year

Average popularity varies by release year, but the collection process appears to use a fairly fixed number of tracks per year. Treat year trends as dataset composition trends rather than complete Spotify market history.

## Broad genre summary

Broad genre is inferred from Spotify artist genre text, not from a hand-labeled track genre field.

| broad_genre        | tracks | avg_popularity | median_popularity | explicit_share | avg_danceability | avg_energy | avg_acousticness | avg_speechiness | avg_valence |
| ------------------ | ------ | -------------- | ----------------- | -------------- | ---------------- | ---------- | ---------------- | --------------- | ----------- |
| Indie/Alternative  | 348    | 72.957         | 73.000            | 0.135          | 0.560            | 0.541      | 0.408            | 0.054           | 0.442       |
| Pop                | 1317   | 72.572         | 73.000            | 0.096          | 0.595            | 0.602      | 0.307            | 0.057           | 0.498       |
| Hip-Hop/Rap        | 2871   | 70.535         | 71.000            | 0.718          | 0.698            | 0.671      | 0.158            | 0.176           | 0.515       |
| Electronic/Dance   | 846    | 70.316         | 70.000            | 0.109          | 0.657            | 0.710      | 0.167            | 0.067           | 0.574       |
| Latin/Reggae       | 68     | 67.382         | 67.000            | 0.059          | 0.722            | 0.600      | 0.249            | 0.102           | 0.668       |
| Other/Unclassified | 1228   | 66.366         | 66.000            | 0.078          | 0.635            | 0.557      | 0.394            | 0.063           | 0.670       |
| R&B/Soul/Funk      | 792    | 65.678         | 65.000            | 0.128          | 0.653            | 0.585      | 0.241            | 0.079           | 0.545       |
| Rock/Metal/Punk    | 2940   | 65.254         | 65.000            | 0.074          | 0.518            | 0.730      | 0.147            | 0.053           | 0.519       |
| Country/Folk       | 647    | 64.790         | 64.000            | 0.012          | 0.598            | 0.650      | 0.267            | 0.037           | 0.569       |
| Jazz/Classical     | 88     | 61.443         | 61.000            | 0.000          | 0.361            | 0.192      | 0.798            | 0.053           | 0.262       |

## Top tracks

| track_name                                              | principal_artist_name | album_name                                              | year | popularity | broad_genre        | danceability | energy | valence |
| ------------------------------------------------------- | --------------------- | ------------------------------------------------------- | ---- | ---------- | ------------------ | ------------ | ------ | ------- |
| Cruel Summer                                            | Taylor Swift          | Lover                                                   | 2019 | 100        | Pop                | 0.552        | 0.702  | 0.564   |
| LALA                                                    | Myke Towers           | LA VIDA ES UNA                                          | 2023 | 99         | Hip-Hop/Rap        | 0.708        | 0.737  | 0.607   |
| Seven (feat. Latto) (Explicit Ver.)                     | Jung Kook             | Seven (feat. Latto)                                     | 2023 | 99         | Pop                | 0.802        | 0.832  | 0.890   |
| What Was I Made For? [From The Motion Picture "Barbie"] | Billie Eilish         | What Was I Made For? [From The Motion Picture "Barbie"] | 2023 | 98         | Electronic/Dance   | 0.444        | 0.091  | 0.142   |
| Dance The Night - From Barbie The Album                 | Dua Lipa              | Dance The Night (From Barbie The Album)                 | 2023 | 97         | Electronic/Dance   | 0.671        | 0.845  | 0.775   |
| vampire                                                 | Olivia Rodrigo        | vampire                                                 | 2023 | 97         | Pop                | 0.511        | 0.532  | 0.322   |
| Columbia                                                | Quevedo               | Columbia                                                | 2023 | 97         | Hip-Hop/Rap        | 0.668        | 0.712  | 0.264   |
| WHERE SHE GOES                                          | Bad Bunny             | WHERE SHE GOES                                          | 2023 | 96         | Hip-Hop/Rap        | 0.652        | 0.800  | 0.234   |
| Paint The Town Red                                      | Doja Cat              | Paint The Town Red                                      | 2023 | 96         | Electronic/Dance   | 0.868        | 0.538  | 0.732   |
| fukumean                                                | Gunna                 | a Gift & a Curse                                        | 2023 | 96         | Hip-Hop/Rap        | 0.847        | 0.622  | 0.220   |
| Sprinter                                                | Dave                  | Sprinter                                                | 2023 | 96         | Hip-Hop/Rap        | 0.916        | 0.583  | 0.661   |
| Daylight                                                | David Kushner         | Daylight                                                | 2023 | 96         | Other/Unclassified | 0.508        | 0.430  | 0.324   |
| Barbie World (with Aqua) [From Barbie The Album]        | Nicki Minaj           | Barbie World (with Aqua) [From Barbie The Album]        | 2023 | 95         | Hip-Hop/Rap        | 0.770        | 0.580  | 0.753   |
| Classy 101                                              | Feid                  | Classy 101                                              | 2023 | 95         | Hip-Hop/Rap        | 0.859        | 0.658  | 0.672   |
| Super Shy                                               | NewJeans              | NewJeans 'Super Shy'                                    | 2023 | 95         | Pop                | 0.776        | 0.817  | 0.515   |

## Feature relationships

| feature                    | correlation_with_popularity |
| -------------------------- | --------------------------- |
| year                       | 0.667                       |
| principal_artist_followers | 0.327                       |
| market_count               | 0.239                       |
| loudness                   | 0.211                       |
| explicit_int               | 0.191                       |
| duration_min               | -0.156                      |
| valence                    | -0.131                      |
| danceability               | 0.100                       |
| instrumentalness           | -0.071                      |
| speechiness                | 0.055                       |
| liveness                   | -0.025                      |
| acousticness               | 0.016                       |

## Audio clusters

The clusters are based only on standardized audio features. They summarize sound profiles, not genre labels.

| cluster | tracks | avg_popularity | explicit_share | danceability | energy | speechiness | acousticness | instrumentalness | valence | tempo   | duration_min | profile_label                    |
| ------- | ------ | -------------- | -------------- | ------------ | ------ | ----------- | ------------ | ---------------- | ------- | ------- | ------------ | -------------------------------- |
| 0       | 1387   | 69.218         | 0.774          | 0.729        | 0.655  | 0.300       | 0.171        | 0.004            | 0.548   | 119.198 | 3.808        | acoustic, danceable, spoken/rap  |
| 3       | 1972   | 68.253         | 0.122          | 0.530        | 0.367  | 0.048       | 0.632        | 0.105            | 0.342   | 111.105 | 3.694        | acoustic, instrumental           |
| 1       | 4430   | 68.229         | 0.179          | 0.706        | 0.696  | 0.059       | 0.177        | 0.019            | 0.722   | 116.370 | 3.652        | acoustic, high-energy, danceable |
| 2       | 3356   | 67.751         | 0.192          | 0.489        | 0.765  | 0.063       | 0.072        | 0.060            | 0.405   | 133.909 | 4.097        | high-energy, instrumental        |

## Model check

The linear model is intentionally simple and interpretable. Coefficients are popularity-point changes per one standard deviation increase in each feature, except the intercept.

| feature          | coefficient |
| ---------------- | ----------- |
| intercept        | 68.177      |
| year             | 5.526       |
| log_followers    | 2.142       |
| market_count     | 1.993       |
| speechiness      | -0.541      |
| danceability     | 0.365       |
| energy           | 0.308       |
| explicit_int     | -0.230      |
| liveness         | -0.217      |
| tempo            | -0.183      |
| acousticness     | 0.153       |
| loudness         | -0.128      |
| duration_min     | -0.123      |
| instrumentalness | 0.028       |
| valence          | -0.025      |

## Output tables

Detailed CSV tables are in `results_analysis/tables/`.
