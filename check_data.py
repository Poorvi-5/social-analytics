from db import get_conn

conn = get_conn()
for r in conn.execute(
    """SELECT p.platform,
              COUNT(*) AS posts,
              COUNT(DISTINCT p.user_id) AS users,
              COUNT(s.post_id) AS with_sentiment
       FROM posts p LEFT JOIN sentiment s ON p.post_id = s.post_id
       GROUP BY p.platform"""
):
    print(dict(r))
conn.close()