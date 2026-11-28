import networkx as nx
import pandas as pd
from db import get_conn

SENT_VAL = {"negative": -1, "neutral": 0, "positive": 1}


def reply_transitions():
    """Parent post ka sentiment -> reply ka sentiment."""
    conn = get_conn()
    df = pd.read_sql_query(
        """SELECT cs.sentiment AS reply_sent, ps.sentiment AS parent_sent
           FROM posts c
           JOIN sentiment cs ON c.post_id = cs.post_id
           JOIN posts p ON c.parent_post_id = p.post_id
           JOIN sentiment ps ON p.post_id = ps.post_id
           WHERE c.platform = 'telegram'""",
        conn,
    )
    conn.close()
    if df.empty:
        return None, None, None

    matrix = pd.crosstab(df["parent_sent"], df["reply_sent"], normalize="index") * 100

    agreement = (df["reply_sent"] == df["parent_sent"]).mean() * 100
    p_parent = df["parent_sent"].value_counts(normalize=True)
    p_reply = df["reply_sent"].value_counts(normalize=True)
    chance = sum(p_parent.get(k, 0) * p_reply.get(k, 0) for k in SENT_VAL) * 100
    return matrix.round(1), round(agreement, 1), round(chance, 1)


def sentiment_graph(top_n=100):
    conn = get_conn()
    posts = pd.read_sql_query(
        """SELECT p.user_id, s.sentiment
           FROM posts p JOIN sentiment s ON p.post_id = s.post_id
           WHERE p.platform = 'telegram'""",
        conn,
    )
    edges = pd.read_sql_query(
        """SELECT source_user, target_user, COUNT(*) AS weight
           FROM interactions
           WHERE source_user LIKE 'tg_%' AND target_user LIKE 'tg_%'
             AND source_user != target_user
           GROUP BY source_user, target_user""",
        conn,
    )
    conn.close()

    posts["val"] = posts["sentiment"].map(SENT_VAL)
    avg = posts.groupby("user_id")["val"].mean().to_dict()

    G = nx.DiGraph()
    for r in edges.itertuples():
        G.add_edge(r.source_user, r.target_user, weight=r.weight)
    if G.number_of_nodes() == 0:
        return None, {}, {}

    pr = nx.pagerank(G, weight="weight")
    top = sorted(pr, key=pr.get, reverse=True)[:top_n]
    return G.subgraph(top).copy(), pr, avg