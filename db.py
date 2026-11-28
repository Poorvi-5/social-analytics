import sqlite3

def get_conn(path="data/social.db"):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_conn()
    conn.executescript("""
    CREATE TABLE IF NOT EXISTS users (
        user_id TEXT PRIMARY KEY,
        platform TEXT NOT NULL,
        username TEXT,
        bio TEXT,
        location TEXT,
        language TEXT,
        followers_count INTEGER,
        created_at TEXT
    );

    CREATE TABLE IF NOT EXISTS posts (
        post_id TEXT PRIMARY KEY,
        platform TEXT NOT NULL,
        user_id TEXT,
        text TEXT,
        created_at TEXT NOT NULL,
        parent_post_id TEXT,
        post_type TEXT,
        likes INTEGER DEFAULT 0,
        shares INTEGER DEFAULT 0,
        FOREIGN KEY (user_id) REFERENCES users(user_id)
    );

    CREATE TABLE IF NOT EXISTS sentiment (
        post_id TEXT PRIMARY KEY,
        sentiment TEXT,
        emotion TEXT,
        is_sarcastic INTEGER,
        score REAL,
        FOREIGN KEY (post_id) REFERENCES posts(post_id)
    );

    CREATE TABLE IF NOT EXISTS interactions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        source_user TEXT,
        target_user TEXT,
        interaction_type TEXT,
        post_id TEXT,
        created_at TEXT
    );

    CREATE INDEX IF NOT EXISTS idx_posts_time ON posts(created_at);
    CREATE INDEX IF NOT EXISTS idx_inter_users ON interactions(source_user, target_user);
    """)
    conn.commit()
    conn.close()

if __name__ == "__main__":
    init_db()
    print("Database ready")