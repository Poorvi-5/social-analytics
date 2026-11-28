import re
import html
from transformers import pipeline
from db import get_conn, init_db

LIMIT = 6000     # kitne posts is run mein process karne hain
BATCH = 32
CHUNK = 500       # itne posts ke baad database mein save

def clean(text):
    text = html.unescape(text)
    text = re.sub(r"@\w+", "@user", text)
    text = re.sub(r"http\S+", "http", text)
    return text.strip()

def main():
    init_db()
    conn = get_conn()
    cur = conn.cursor()

    rows = cur.execute(
        """SELECT p.post_id, p.text
           FROM posts p
           LEFT JOIN sentiment s ON p.post_id = s.post_id
           WHERE s.post_id IS NULL
           ORDER BY CASE WHEN p.platform = 'telegram' THEN 0 ELSE 1 END
           LIMIT ?""",
        (LIMIT,),
    ).fetchall()

    if not rows:
        print("Koi naya post process karne ke liye nahi hai")
        return

    print(f"{len(rows)} posts process honge. Models load ho rahe hain...")

    sent_pipe = pipeline(
        "text-classification",
        model="cardiffnlp/twitter-roberta-base-sentiment-latest",
        truncation=True, max_length=128, device=-1,
    )
    emo_pipe = pipeline(
        "text-classification",
        model="j-hartmann/emotion-english-distilroberta-base",
        truncation=True, max_length=128, device=-1,
    )

    done = 0
    for i in range(0, len(rows), CHUNK):
        chunk = rows[i:i + CHUNK]
        ids = [r["post_id"] for r in chunk]
        texts = [clean(r["text"]) for r in chunk]

        sent_out = sent_pipe(texts, batch_size=BATCH)
        emo_out = emo_pipe(texts, batch_size=BATCH)

        records = [
            (pid, s["label"].lower(), e["label"].lower(), None, float(s["score"]))
            for pid, s, e in zip(ids, sent_out, emo_out)
        ]
        cur.executemany(
            """INSERT OR REPLACE INTO sentiment
               (post_id, sentiment, emotion, is_sarcastic, score)
               VALUES (?, ?, ?, ?, ?)""",
            records,
        )
        conn.commit()
        done += len(chunk)
        print(f"{done}/{len(rows)} done")

    print("\nSentiment counts:")
    for r in cur.execute("SELECT sentiment, COUNT(*) c FROM sentiment GROUP BY sentiment"):
        print(f"  {r['sentiment']}: {r['c']}")

    print("\nEmotion counts:")
    for r in cur.execute("SELECT emotion, COUNT(*) c FROM sentiment GROUP BY emotion ORDER BY c DESC"):
        print(f"  {r['emotion']}: {r['c']}")

    conn.close()

if __name__ == "__main__":
    main()