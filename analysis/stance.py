import re
from langdetect import detect, LangDetectException
from transformers import pipeline
from db import get_conn, init_db

TARGET_NAME = "the Indian cricket team"
TARGET_REGEX = (
    r"\b(?:india|indian|team india|bcci|men in blue|rohit|kohli|virat|"
    r"gill|bumrah|dhoni|hardik|pant)\b"
)
LIMIT = 1500
BATCH = 8
CHUNK = 100
MIN_LEN = 20

LABELS = {
    "supportive of": "support",
    "critical of": "against",
    "neutral towards": "neutral",
}


def is_english(text):
    try:
        return detect(text) == "en"
    except LangDetectException:
        return False


def main():
    init_db()
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        """CREATE TABLE IF NOT EXISTS stance (
               post_id TEXT PRIMARY KEY,
               target TEXT,
               stance TEXT,
               score REAL
           )"""
    )

    rows = cur.execute(
        """SELECT p.post_id, p.text
           FROM posts p
           LEFT JOIN stance st ON p.post_id = st.post_id
           WHERE p.platform = 'telegram' AND st.post_id IS NULL"""
    ).fetchall()
    print(f"1. Telegram posts jinpe stance baaki hai: {len(rows)}")

    pattern = re.compile(TARGET_REGEX, re.IGNORECASE)
    rows = [r for r in rows if pattern.search(r["text"])]
    print(f"2. India keywords wale: {len(rows)}")

    rows = [r for r in rows if len(r["text"]) >= MIN_LEN]
    print(f"3. {MIN_LEN} characters se lambe: {len(rows)}")

    rows = [r for r in rows if is_english(r["text"])]
    print(f"4. English (post-level): {len(rows)}")

    rows = rows[:LIMIT]
    if not rows:
        print("Koi post nahi bacha. Upar ke counts dekho, kahan zero hua.")
        return

    print(f"\n{len(rows)} posts process honge. Model load ho raha hai...")
    clf = pipeline(
        "zero-shot-classification",
        model="valhalla/distilbart-mnli-12-3",
        device=-1,
    )

    done = 0
    for i in range(0, len(rows), CHUNK):
        chunk = rows[i:i + CHUNK]
        texts = [r["text"][:300] for r in chunk]
        out = clf(
            texts,
            candidate_labels=list(LABELS.keys()),
            hypothesis_template="The writer is {} " + TARGET_NAME + ".",
            batch_size=BATCH,
        )
        records = [
            (r["post_id"], TARGET_NAME, LABELS[o["labels"][0]], float(o["scores"][0]))
            for r, o in zip(chunk, out)
        ]
        cur.executemany(
            "INSERT OR REPLACE INTO stance (post_id, target, stance, score) VALUES (?, ?, ?, ?)",
            records,
        )
        conn.commit()
        done += len(chunk)
        print(f"{done}/{len(rows)} done")

    print("\nStance counts:")
    for r in cur.execute("SELECT stance, COUNT(*) c FROM stance GROUP BY stance"):
        print(f"  {r['stance']}: {r['c']}")
    conn.close()


if __name__ == "__main__":
    main()