# AI-Driven Social Media Analytics Framework

SIH26152 (NTRO) major project. An end-to-end pipeline that collects social media
posts, stores them in a time-stamped database, and turns them into audience
intelligence: sentiment and emotion, demographics, trends, influence networks and stance.

## Features

| Module | What it does | Tech |
|---|---|---|
| A. Data collection | Telegram groups (live, Telethon) and X (Sentiment140 dataset), common SQLite schema | Telethon, pandas, SQLite |
| B. Sentiment | Sentiment, emotion (anxiety, excitement, etc.), sarcasm and support/against stance over time | HuggingFace Transformers |
| C. Demographics | Aggregate, anonymized language, interest and activity-time profiles | langdetect, rules |
| D. Trends | Rising keywords per day and a slope-based emerging-keyword forecast | scikit-learn, NumPy |
| E. Network | Mention, reply and forward graph, PageRank influencers, communities, sentiment spread | NetworkX, PyVis |
| Dashboard | Interactive 5-tab dashboard | Streamlit, Plotly |

## Project structure

    social-analytics/
    ├── collectors/       # Telegram collector, Sentiment140 loader
    ├── analysis/         # sentiment, sarcasm, stance, trends, network, demographics
    ├── dashboard/        # Streamlit app
    ├── db.py             # SQLite schema
    ├── config.example.py # copy to config.py and add your Telegram API keys
    └── requirements.txt

## Setup

    python -m venv venv
    venv\Scripts\activate
    pip install -r requirements.txt
    python db.py

Copy `config.example.py` to `config.py` and fill in your Telegram `api_id`,
`api_hash` (from my.telegram.org) and the public groups you want to collect.

## Run the pipeline

    python -m collectors.load_sentiment140      # X data (download the CSV from Kaggle into data/)
    python -m collectors.telegram_collector     # live Telegram data
    python -m analysis.run_sentiment
    python -m analysis.run_sarcasm
    python -m analysis.stance
    streamlit run dashboard/app.py

## Privacy

Only public groups are used. Telegram user ids are salted and hashed, usernames
are not stored, demographics are shown only as aggregates, and categories with
fewer than 5 users are hidden.

## Limitations

- Public Telegram data has no age field, so age brackets are not estimated.
- Emotion models are English-only, so Hinglish or Hindi posts are noisier.
- X data comes from the Sentiment140 dataset (2009) because the live X API is paid.
- Stance uses zero-shot classification on one fixed target (the Indian cricket team).
- Instagram, Facebook, Reddit and YouTube connectors are future work.

## Dataset credit

Sentiment140 (Go, Bhayani, Huang, Stanford University), downloaded from Kaggle.