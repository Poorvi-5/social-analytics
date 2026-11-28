import re
import pandas as pd
from db import get_conn, init_db

CSV_PATH = "data/training.1600000.processed.noemoticon.csv"
SAMPLE_SIZE = 50000  # poora 16 lakh nahi, laptop slow ho jayega

def main():
    init_db()

    df = pd.read_csv(
        CSV_PATH,
        encoding="latin-1",
        header=None,
        names=["target", "ids", "date", "flag", "user", "text"],
    )
    df = df.sample(SAMPLE_SIZE, random_state=42).reset_index(drop=True)

    # "Tue Jun 16 18:18:12 PDT 2009" -> timezone wala word hata kar proper datetime
    clean_date = df["date"].str.replace(r"\s[A-Z]{3,4}\s", " ", regex=True)
    df["created_at"] = pd.to_datetime(
        clean_date, format="%a %b %d %H:%M:%S %Y"
    ).dt.strftime("%Y-%m-%d %H:%M:%S")

    conn = get_conn()
    cur = conn.cursor()

    # users
    users = [(u, "x", u) for u in df["user"].unique()]
    cur.executemany(
        "INSERT OR IGNORE INTO users (user_id, platform, username) VALUES (?, ?, ?)",
        users,
    )

    # posts
    posts = [
        (f"x_{row.ids}", "x", row.user, row.text, row.created_at, "post")
        for row in df.itertuples()
    ]
    cur.executemany(
        """INSERT OR IGNORE INTO posts
           (post_id, platform, user_id, text, created_at, post_type)
           VALUES (?, ?, ?, ?, ?, ?)""",
        posts,
    )

    # interactions (@mentions se network banega)
    interactions = []
    for row in df.itertuples():
        for target in set(re.findall(r"@(\w+)", row.text)):
            interactions.append(
                (row.user, target, "mention", f"x_{row.ids}", row.created_at)
            )
    cur.executemany(
        """INSERT INTO interactions
           (source_user, target_user, interaction_type, post_id, created_at)
           VALUES (?, ?, ?, ?, ?)""",
        interactions,
    )

    conn.commit()

    for table in ["users", "posts", "interactions"]:
        n = cur.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        print(f"{table}: {n} rows")

    conn.close()

if __name__ == "__main__":
    main()