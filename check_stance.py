import re
import pandas as pd
from collections import Counter
from db import get_conn

conn = get_conn()
df = pd.read_sql_query(
    """SELECT p.post_id, p.text, u.language
       FROM posts p JOIN users u ON p.user_id = u.user_id
       WHERE p.platform = 'telegram'""",
    conn,
)
conn.close()

print(f"Telegram posts: {len(df)}")
print("\nUser language counts:")
print(df["language"].fillna("None").value_counts().head(8).to_string())

pattern = re.compile(r"\b(india|indian|team india|bcci|men in blue)\b", re.IGNORECASE)
hit = df["text"].str.contains(pattern)
print(f"\nPosts with India keywords (any language): {hit.sum()}")
print(f"Posts with India keywords AND language == en: {(hit & (df['language'] == 'en')).sum()}")

STOP = {"the", "and", "you", "that", "this", "with", "have", "for", "not", "are",
        "but", "was", "his", "they", "what", "who", "all", "will", "can", "just",
        "bhai", "hai", "kya", "nahi", "ho", "ka", "ki", "ke", "se", "me", "ko"}
words = Counter()
for t in df["text"]:
    for w in re.findall(r"[A-Za-z]{3,}", t.lower()):
        if w not in STOP:
            words[w] += 1
print("\nTop 40 words in these chats:")
print(", ".join(f"{w}({c})" for w, c in words.most_common(40)))

print("\n10 random posts:")
for t in df["text"].sample(min(10, len(df)), random_state=1):
    print(" -", t[:120].replace("\n", " "))