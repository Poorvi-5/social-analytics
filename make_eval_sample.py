import pandas as pd
from db import get_conn

conn = get_conn()
df = pd.read_sql_query(
    """SELECT p.post_id, p.text
       FROM posts p JOIN sentiment s ON p.post_id = s.post_id
       WHERE p.platform = 'telegram' AND LENGTH(p.text) >= 25""",
    conn,
)
conn.close()

sample = df.sample(100, random_state=7).reset_index(drop=True)
sample["text"] = sample["text"].str.replace(r"\s+", " ", regex=True).str.slice(0, 300)
sample["my_label"] = ""
sample.to_csv("data/eval_sample.csv", index=False, encoding="utf-8-sig")
print("Ban gayi: data/eval_sample.csv (100 posts)")