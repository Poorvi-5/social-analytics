import re
import pandas as pd
from db import get_conn

MIN_GROUP = 5  # isse kam users wali category hide (privacy)

INTERESTS = {
    "sports": r"\b(cricket|match|ipl|wicket|innings|bowler|batsman|goal|football|team|player|score|tournament|kohli|dhoni|rohit)\b",
    "tech": r"\b(ai|software|code|coding|app|phone|laptop|python|startup|tech|internet|data)\b",
    "finance": r"\b(stock|market|invest|crypto|bitcoin|trading|price|money|bank|share)\b",
    "politics": r"\b(election|government|minister|party|vote|policy|politics|parliament)\b",
    "entertainment": r"\b(movie|film|song|music|actor|actress|series|show|bollywood)\b",
    "gaming": r"\b(game|gaming|pubg|bgmi|playstation|xbox|esports|gamer)\b",
    "news": r"\b(news|breaking|report|update|announced)\b",
}


def load(platform="telegram"):
    conn = get_conn()
    df = pd.read_sql_query(
        """SELECT p.user_id, p.text, p.created_at, u.language
           FROM posts p LEFT JOIN users u ON p.user_id = u.user_id
           WHERE p.platform = ?""",
        conn,
        params=(platform,),
    )
    conn.close()
    df["created_at"] = pd.to_datetime(df["created_at"])
    return df


def language_profile(df):
    users = df.drop_duplicates("user_id")
    out = users["language"].fillna("unknown").value_counts().reset_index()
    out.columns = ["language", "users"]
    return out[out["users"] >= MIN_GROUP]


def hourly_activity(df):
    out = df["created_at"].dt.hour.value_counts().sort_index().reset_index()
    out.columns = ["hour_utc", "posts"]
    return out


def interest_profile(df):
    text = df["text"].str.lower()
    rows = []
    for name, pattern in INTERESTS.items():
        hit = text.str.contains(pattern, regex=True)
        users = df.loc[hit, "user_id"].nunique()
        if users >= MIN_GROUP:
            rows.append({"interest": name, "users": users, "posts": int(hit.sum())})
    if not rows:
        return pd.DataFrame(columns=["interest", "users", "posts"])
    return pd.DataFrame(rows).sort_values("users", ascending=False).reset_index(drop=True)


if __name__ == "__main__":
    df = load()
    if df.empty:
        print("Telegram data nahi mila. Pehle collector chalao.")
    else:
        print(f"Posts: {len(df)} | Users: {df['user_id'].nunique()}")
        print("\nLanguages:\n", language_profile(df).to_string(index=False))
        print("\nInterests:\n", interest_profile(df).to_string(index=False))