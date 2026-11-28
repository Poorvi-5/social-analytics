import re
import html
import numpy as np
import pandas as pd
from scipy import sparse
from sklearn.feature_extraction.text import CountVectorizer, ENGLISH_STOP_WORDS
from db import get_conn

EXTRA_STOP = {
    "im", "ive", "dont", "didnt", "cant", "wont", "isnt", "wasnt", "doesnt",
    "just", "like", "got", "going", "know", "really", "amp", "quot", "gt", "lt",
    "lol", "oh", "yeah", "hey", "ur", "day", "today", "time", "http",
}
STOP = list(ENGLISH_STOP_WORDS | EXTRA_STOP)


def clean(text):
    text = html.unescape(text).lower()
    text = re.sub(r"http\S+|@\w+", " ", text)
    text = text.replace("'", "")
    text = re.sub(r"[^a-z\s]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def load_posts():
    conn = get_conn()
    df = pd.read_sql_query("SELECT created_at, text FROM posts", conn)
    conn.close()
    df["created_at"] = pd.to_datetime(df["created_at"])
    df["day"] = df["created_at"].dt.date
    df["clean"] = df["text"].map(clean)
    return df


def build_daily_counts(df, min_df=30, max_features=4000):
    """Har din, har keyword kitne posts mein aaya (days x keywords table)."""
    cv = CountVectorizer(
        stop_words=STOP, ngram_range=(1, 2),
        min_df=min_df, max_features=max_features, binary=True,
    )
    X = cv.fit_transform(df["clean"])
    day_codes, days = pd.factorize(df["day"], sort=True)
    D = sparse.csr_matrix(
        (np.ones(len(df)), (day_codes, np.arange(len(df)))),
        shape=(len(days), len(df)),
    )
    counts = pd.DataFrame(
        (D @ X).toarray(), index=days, columns=cv.get_feature_names_out()
    )
    posts_per_day = pd.Series(np.bincount(day_codes), index=days)
    return counts, posts_per_day


def rising_terms(counts, posts_per_day, day, lookback=7, min_count=5, top_n=15):
    days = list(counts.index)
    i = days.index(day)
    prev_days = days[max(0, i - lookback):i]
    cols = ["keyword", "posts_that_day", "per_1000_that_day", "per_1000_before", "rise_x"]
    if not prev_days:
        return pd.DataFrame(columns=cols)

    share = counts.div(posts_per_day, axis=0) * 1000
    cur = share.loc[day]
    prev = share.loc[prev_days].mean()
    score = (cur + 1) / (prev + 1)

    out = pd.DataFrame({
        "keyword": counts.columns,
        "posts_that_day": counts.loc[day].values,
        "per_1000_that_day": cur.values.round(1),
        "per_1000_before": prev.values.round(1),
        "rise_x": score.values.round(2),
    })
    out = out[out["posts_that_day"] >= min_count]
    return out.sort_values("rise_x", ascending=False).head(top_n).reset_index(drop=True)


def predict_rising(counts, posts_per_day, window=7, top_n=15):
    """Pichle `window` din ka slope: jo keyword sabse tezi se upar ja raha hai."""
    share = counts.div(posts_per_day, axis=0) * 1000
    recent = share.tail(window)
    if len(recent) < 3:
        return pd.DataFrame(columns=["keyword", "trend_slope", "latest_per_1000"])
    x = np.arange(len(recent))
    slopes = np.polyfit(x, recent.values, 1)[0]
    out = pd.DataFrame({
        "keyword": share.columns,
        "trend_slope": slopes.round(3),
        "latest_per_1000": recent.iloc[-1].values.round(1),
    })
    return out.sort_values("trend_slope", ascending=False).head(top_n).reset_index(drop=True)


if __name__ == "__main__":
    df = load_posts()
    counts, ppd = build_daily_counts(df)
    last_day = counts.index[-1]
    print(f"Days in data: {len(counts)}  |  Keywords tracked: {counts.shape[1]}")
    print(f"\nTop overall keywords:\n{counts.sum().sort_values(ascending=False).head(10)}")
    print(f"\nRising on {last_day}:")
    print(rising_terms(counts, ppd, last_day, top_n=10).to_string(index=False))