import sys
import pandas as pd

sys.stdout.reconfigure(errors="replace")

PATH = sys.argv[1] if len(sys.argv) > 1 else "data/eval_sample.csv"
df = pd.read_csv(PATH, encoding="utf-8-sig", dtype=str).fillna("")

MAP = {"p": "positive", "n": "negative", "u": "neutral"}

todo = df.index[df["my_label"].str.strip() == ""].tolist()
print(f"Total posts: {len(df)} | Baaki: {len(todo)}")
print("Keys: p = positive, n = negative, u = neutral, q = quit (progress save ho jata hai)\n")

for count, i in enumerate(todo, 1):
    print(f"--- Post {count}/{len(todo)} ---")
    print(df.at[i, "text"])
    while True:
        key = input("p / n / u / q > ").strip().lower()
        if key in MAP or key == "q":
            break
        print("Sirf p, n, u ya q dabao.")
    if key == "q":
        break
    df.at[i, "my_label"] = MAP[key]
    df.to_csv(PATH, index=False, encoding="utf-8-sig")
    print()

done = (df["my_label"].str.strip() != "").sum()
print(f"\nLabeled: {done}/{len(df)}")