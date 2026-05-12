# 🏏 Cricket Score Tracker

A self-contained Streamlit app for cricket fans, scorers, and analysts.
No API keys, no internet calls — runs entirely on an in-memory match
engine and a deterministic synthetic dataset.

## Features

- **Live Scoring** — ball-by-ball scorer with strike rotation, extras
  (wide / no-ball / bye / leg-bye), wickets, undo, and a rolling
  timeline of recent deliveries.
- **Scorecard** — auto-generated batting and bowling cards with strike
  rate, economy, overs, fours/sixes — exportable as CSV.
- **History Explorer** — ~400 generated matches across T20I / ODI /
  Test with filters for format, team, and year; win counts and
  venue-wise averages charted.
- **Head-to-Head** — compare any two teams across all formats with
  win/loss/tie tallies and a full meeting list.
- **About** — explains the scoring rules the engine applies.

## Quick start

```bash
pip install -r requirements.txt
streamlit run app.py
```

Then open the URL Streamlit prints (defaults to http://localhost:8501).

## Scoring rules implemented

| Event       | Adds to striker | Adds to bowler runs | Counts as legal ball |
|-------------|-----------------|---------------------|----------------------|
| Run (0–6)   | Yes             | Yes                 | Yes                  |
| Wide        | No              | 1 + extra runs      | No                   |
| No ball     | Runs off bat    | 1 + total           | No                   |
| Bye         | No              | No                  | Yes                  |
| Leg bye     | No              | No                  | Yes                  |
| Wicket      | Ball faced only | No                  | Yes                  |

Strike rotates on odd runs and at the end of each over. The innings
closes on 10 wickets, max overs reached, or target chased.

## File layout

```
cricket-score-tracker/
├── app.py             # Streamlit app (UI + match engine + dataset)
├── requirements.txt   # streamlit, pandas
└── README.md
```

## Why synthetic data?

The brief required no API keys. `load_history()` uses a seeded RNG
(`random.Random(42)`) so the dataset is deterministic across reruns —
every user sees the same matches, but no network access is needed. The
player rosters in `PLAYERS` are static squads for each of the ten
participating nations.

## Tech

- [Streamlit](https://streamlit.io) for the UI
- [pandas](https://pandas.pydata.org) for data wrangling
- Pure-Python dataclasses for the match engine
