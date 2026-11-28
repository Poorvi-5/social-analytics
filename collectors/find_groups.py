from langdetect import detect, LangDetectException
from telethon.sync import TelegramClient
from telethon.tl.functions.contacts import SearchRequest
from telethon.tl.types import Channel
import config

KEYWORDS = ["cricket", "cricket discussion", "ipl", "cricket chat"]


def is_english(text):
    try:
        return detect(text) == "en"
    except LangDetectException:
        return False


with TelegramClient("tg_session", config.API_ID, config.API_HASH) as client:
    seen, results = set(), []
    for kw in KEYWORDS:
        res = client(SearchRequest(q=kw, limit=30))
        for chat in res.chats:
            if not isinstance(chat, Channel) or not chat.megagroup or not chat.username:
                continue
            if chat.username in seen:
                continue
            seen.add(chat.username)
            try:
                msgs = [m for m in client.get_messages(chat, limit=100) if m.text]
            except Exception:
                continue
            if len(msgs) < 20:
                continue
            replies = sum(1 for m in msgs if m.reply_to)
            english = sum(is_english(m.text) for m in msgs)
            results.append((chat.username, getattr(chat, "participants_count", "?"),
                            len(msgs), replies, english, msgs[0].date.date()))

    results.sort(key=lambda r: (r[4], r[3]), reverse=True)
    print(f"\n{'username':30} {'members':>8} {'texts':>6} {'replies':>8} {'english':>8}  last_msg")
    for r in results:
        print(f"{r[0]:30} {str(r[1]):>8} {r[2]:>6} {r[3]:>8} {r[4]:>8}  {r[5]}")