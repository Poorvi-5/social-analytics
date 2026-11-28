import re
import html
from transformers import pipeline
from db import get_conn, init_db

LIMIT = 6000
BATCH = 32
CHUNK = 500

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
           JOIN sentiment s ON p.post_id = s.post_id
           WHERE s.is_sarcastic IS NULL
           LIMIT ?""",
        (LIMIT,),
    ).fetchall()

    if not rows:
        print("Koi naya post process karne ke liye nahi hai")
        return

    print(f"{len(rows)} posts process honge. Model load ho raha hai...")

    irony_pipe = pipeline(
        "text-classification",
        model="cardiffnlp/twitter-roberta-base-irony",
        truncation=True, max_length=128, device=-1,
    )

    done = 0
    for i in range(0, len(rows), CHUNK):
        chunk = rows[i:i + CHUNK]
        ids = [r["post_id"] for r in chunk]
        texts = [clean(r["text"]) for r in chunk]

        out = irony_pipe(texts, batch_size=BATCH)
        records = [
            (1 if o["label"].lower() == "irony" else 0, pid)
            for pid, o in zip(ids, out)
        ]
        cur.executemany(
            "UPDATE sentiment SET is_sarcastic = ? WHERE post_id = ?", records
        )
        conn.commit()
        done += len(chunk)
        print(f"{done}/{len(rows)} done")

    print("\nSarcasm counts:")
    for r in cur.execute(
        "SELECT is_sarcastic, COUNT(*) c FROM sentiment GROUP BY is_sarcastic"
    ):
        print(f"  {r['is_sarcastic']}: {r['c']}")

    conn.close()

if __name__ == "__main__":
    main()