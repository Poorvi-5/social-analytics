import pandas as pd
from db import get_conn

conn = get_conn()
df = pd.read_sql_query(
    """SELECT p.post_id, p.text, s.sentiment
       FROM posts p JOIN sentiment s ON p.post_id = s.post_id
       WHERE p.platform = 'telegram' AND p.post_type = 'reply'
         AND LENGTH(p.text) >= 25""",
    conn,
)
conn.close()

# bot, command aur news-channel posts hatao
bad = df["text"].str.contains(r"━|@Cricket_Exp|^/|\*\*", regex=True)
df = df[~bad]
print("Available replies by model label:")
print(df["sentiment"].value_counts())

parts = []
for label, n in (("positive", 34), ("negative", 33), ("neutral", 33)):
    g = df[df["sentiment"] == label]
    parts.append(g.sample(min(n, len(g)), random_state=11))

sample = pd.concat(parts).sample(frac=1, random_state=3).reset_index(drop=True)
sample = sample[["post_id", "text"]]
sample["text"] = sample["text"].str.replace(r"\s+", " ", regex=True).str.slice(0, 300)
sample["my_label"] = ""
sample.to_csv("data/eval_sample2.csv", index=False, encoding="utf-8-sig")
print(f"\nBan gayi: data/eval_sample2.csv ({len(sample)} posts)")