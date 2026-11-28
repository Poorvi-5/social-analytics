import networkx as nx
import pandas as pd
from db import get_conn


def build_graph():
    conn = get_conn()
    df = pd.read_sql_query(
        """SELECT source_user, target_user, COUNT(*) AS weight
           FROM interactions
           WHERE source_user != target_user
           GROUP BY source_user, target_user""",
        conn,
    )
    conn.close()

    G = nx.DiGraph()
    for r in df.itertuples():
        G.add_edge(r.source_user, r.target_user, weight=r.weight)
    return G


def influencer_table(G, top_n=20):
    pr = nx.pagerank(G, weight="weight")
    rows = [
        {
            "user": n,
            "pagerank": pr[n],
            "mentioned_by": G.in_degree(n),
            "mentions_others": G.out_degree(n),
        }
        for n in G.nodes
    ]
    return (
        pd.DataFrame(rows)
        .sort_values("pagerank", ascending=False)
        .head(top_n)
        .reset_index(drop=True)
    )


def top_subgraph(G, top_n=150):
    """Visualization ke liye sirf top influencers + unke connections."""
    pr = nx.pagerank(G, weight="weight")
    top_nodes = sorted(pr, key=pr.get, reverse=True)[:top_n]
    return G.subgraph(top_nodes).copy(), pr


def detect_communities(H):
    comms = nx.community.louvain_communities(H.to_undirected(), seed=42)
    mapping = {}
    for i, group in enumerate(comms):
        for node in group:
            mapping[node] = i
    return mapping


if __name__ == "__main__":
    G = build_graph()
    print(f"Nodes (users): {G.number_of_nodes()}")
    print(f"Edges (mentions): {G.number_of_edges()}")
    print("\nTop influencers:")
    print(influencer_table(G, 10).to_string(index=False))