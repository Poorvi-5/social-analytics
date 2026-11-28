import re
import hashlib
from langdetect import detect, LangDetectException
from telethon.sync import TelegramClient
from db import get_conn, init_db
import config

LIMIT_PER_GROUP = 1500
SALT = "social-analytics-2026"


def anon(raw_id):
    """Real Telegram id ko hash kar dete hain, taaki user anonymized rahe."""
    return "tg_" + hashlib.sha256(f"{SALT}{raw_id}".encode()).hexdigest()[:12]


def detect_lang(text):
    try:
        return detect(text)
    except LangDetectException:
        return None


def peer_id(peer):
    return getattr(peer, "channel_id", None) or getattr(peer, "user_id", None)


def reaction_count(m):
    try:
        return sum(r.count for r in m.reactions.results) if m.reactions else 0
    except Exception:
        return 0


def main():
    init_db()
    conn = get_conn()
    cur = conn.cursor()

    with TelegramClient("tg_session", config.API_ID, config.API_HASH) as client:
        for name in config.CHANNELS:
            print(f"\n{name} se data aa raha hai...")
            try:
                entity = client.get_entity(name)
            except Exception as e:
                print(f"  skip ({e})")
                continue

            msgs = [m for m in client.iter_messages(entity, limit=LIMIT_PER_GROUP) if m.text]
            author = {m.id: anon(m.sender_id or entity.id) for m in msgs}

            users, posts, inters = {}, [], []
            for m in msgs:
                uid = author[m.id]
                pid = f"tg_{entity.id}_{m.id}"
                created = m.date.strftime("%Y-%m-%d %H:%M:%S")

                if uid not in users:
                    users[uid] = detect_lang(m.text)

                parent, ptype = None, "post"
                if m.reply_to and m.reply_to.reply_to_msg_id:
                    parent = f"tg_{entity.id}_{m.reply_to.reply_to_msg_id}"
                    ptype = "reply"
                    target = author.get(m.reply_to.reply_to_msg_id)
                    if target and target != uid:
                        inters.append((uid, target, "reply", pid, created))

                if m.fwd_from and m.fwd_from.from_id:
                    src = peer_id(m.fwd_from.from_id)
                    if src:
                        inters.append((uid, anon(src), "forward", pid, created))

                posts.append((pid, "telegram", uid, m.text, created, parent, ptype,
                              reaction_count(m), m.forwards or 0))

            cur.executemany(
                "INSERT OR IGNORE INTO users (user_id, platform, language) VALUES (?, 'telegram', ?)",
                list(users.items()),
            )
            cur.executemany(
                """INSERT OR IGNORE INTO posts
                   (post_id, platform, user_id, text, created_at,
                    parent_post_id, post_type, likes, shares)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                posts,
            )
            cur.executemany(
                """INSERT INTO interactions
                   (source_user, target_user, interaction_type, post_id, created_at)
                   VALUES (?, ?, ?, ?, ?)""",
                inters,
            )
            conn.commit()
            print(f"  {len(posts)} posts, {len(users)} users, {len(inters)} interactions")

    n = cur.execute("SELECT COUNT(*) FROM posts WHERE platform='telegram'").fetchone()[0]
    print(f"\nDatabase mein total Telegram posts: {n}")
    conn.close()


if __name__ == "__main__":
    main()