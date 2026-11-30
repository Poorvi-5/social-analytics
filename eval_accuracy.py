import pandas as pd
from sklearn.metrics import accuracy_score, classification_report
from db import get_conn

try:
    mine = pd.read_csv("data/eval_sample.csv", encoding="utf-8-sig")
except UnicodeDecodeError:
    mine = pd.read_csv("data/eval_sample.csv", encoding="cp1252")

mine["my_label"] = mine["my_label"].astype(str).str.strip().str.lower()
mine = mine[mine["my_label"].isin(["positive", "negative", "neutral"])]
print(f"Labeled posts: {len(mine)}")

conn = get_conn()
model = pd.read_sql_query("SELECT post_id, sentiment FROM sentiment", conn)
conn.close()

df = mine.merge(model, on="post_id")
print(f"\nSentiment accuracy: {accuracy_score(df['my_label'], df['sentiment']) * 100:.1f}%\n")
print(classification_report(df["my_label"], df["sentiment"], zero_division=0))
print("Confusion matrix (rows = meri label, columns = model):")
print(pd.crosstab(df["my_label"], df["sentiment"]))