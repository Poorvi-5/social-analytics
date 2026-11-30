import pandas as pd
from db import get_conn

mine = pd.read_csv("data/eval_sample2.csv", encoding="utf-8-sig", dtype=str).fillna("")
mine["my_label"] = mine["my_label"].str.strip().str.lower()
mine = mine[mine["my_label"].isin(["positive", "negative", "neutral"])]
print(f"Labeled posts: {len(mine)}")

conn = get_conn()
model = pd.read_sql_query("SELECT post_id, sentiment FROM sentiment", conn)
conn.close()
df = mine.merge(model, on="post_id")

print("\nModel ne jo label diya, usme se kitne sahi nikle (precision):")
for cls in ["positive", "negative", "neutral"]:
    sub = df[df["sentiment"] == cls]
    if len(sub):
        ok = (sub["my_label"] == cls).sum()
        print(f"  {cls:9}: {ok}/{len(sub)} = {ok / len(sub) * 100:.1f}%")

print(f"\nOverall agreement: {(df['my_label'] == df['sentiment']).mean() * 100:.1f}%")
print("\nConfusion matrix (rows = meri label, columns = model):")
print(pd.crosstab(df["my_label"], df["sentiment"]))