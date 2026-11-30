import os
import sys

# project root ko path mein daalna, taaki db.py aur analysis/ import ho sake
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pandas as pd
import plotly.express as px
import streamlit as st
import streamlit.components.v1 as components
from pyvis.network import Network

from db import get_conn
from analysis.network import build_graph, influencer_table, top_subgraph, detect_communities
from analysis.trends import clean, build_daily_counts, rising_terms, predict_rising
from analysis.demographics import load as load_demo, language_profile, hourly_activity, interest_profile
from analysis.spread import reply_transitions, sentiment_graph

st.set_page_config(page_title="SocioTrac", layout="wide")
st.title("SocioTrac: An AI-Driven Social Media Analytics Platform")

EMOTION_MAP = {"fear": "anxiety", "joy": "excitement", "surprise": "excitement"}
SENT_COLORS = {"negative": "#e74c3c", "neutral": "#95a5a6", "positive": "#2ecc71"}
STANCE_COLORS = {"support": "#2ecc71", "against": "#e74c3c", "neutral": "#95a5a6"}
PALETTE = ["#e74c3c", "#3498db", "#2ecc71", "#f39c12", "#9b59b6",
           "#1abc9c", "#e67e22", "#34495e", "#fd79a8", "#00b894"]


# ---------------- Helpers ----------------
def dl(label, frame, filename):
    """CSV download button (utf-8-sig, taaki Excel mein emoji/Hindi sahi dikhe)."""
    st.download_button(
        label,
        frame.to_csv(index=False).encode("utf-8-sig"),
        file_name=filename,
        mime="text/csv",
        key=filename,
    )


def show_graph(net, path=None):
    net.set_options("""
    {
      "physics": {
        "solver": "forceAtlas2Based",
        "forceAtlas2Based": {
          "gravitationalConstant": -60,
          "springLength": 120,
          "centralGravity": 0.02
        },
        "stabilization": {"iterations": 250, "fit": true}
      },
      "interaction": {"hover": true}
    }
    """)
    components.html(net.generate_html(), height=620, scrolling=False)


# ---------------- Data loaders ----------------
@st.cache_data
def load_data():
    conn = get_conn()
    df = pd.read_sql_query(
        """SELECT p.post_id, p.platform, p.created_at,
                  s.sentiment, s.emotion, s.is_sarcastic, s.score
           FROM posts p JOIN sentiment s ON p.post_id = s.post_id""",
        conn,
    )
    conn.close()
    df["created_at"] = pd.to_datetime(df["created_at"])
    df["emotion"] = df["emotion"].replace(EMOTION_MAP)
    return df


@st.cache_data
def load_stance():
    conn = get_conn()
    try:
        df = pd.read_sql_query(
            """SELECT p.created_at, st.stance
               FROM stance st JOIN posts p ON st.post_id = p.post_id""",
            conn,
        )
    except Exception:
        df = pd.DataFrame(columns=["created_at", "stance"])
    conn.close()
    df["created_at"] = pd.to_datetime(df["created_at"])
    return df


@st.cache_data
def get_trend_data(platform):
    conn = get_conn()
    df = pd.read_sql_query(
        "SELECT created_at, text FROM posts WHERE platform = ?",
        conn, params=(platform,),
    )
    conn.close()
    df["created_at"] = pd.to_datetime(df["created_at"])
    df["day"] = df["created_at"].dt.date
    df["clean"] = df["text"].map(clean)
    return build_daily_counts(df, min_df=30 if platform == "x" else 8)


@st.cache_data
def get_x_network():
    G = build_graph()
    Gx = G.subgraph([n for n in G.nodes if not str(n).startswith("tg_")]).copy()
    table = influencer_table(Gx, 20)
    H, pr = top_subgraph(Gx, 150)
    comm = detect_communities(H)
    return Gx.number_of_nodes(), Gx.number_of_edges(), table, H, pr, comm


@st.cache_data
def get_tg_network():
    return sentiment_graph(100)


# ---------------- Sidebar ----------------
df_all = load_data()
if df_all.empty:
    st.warning("Database mein sentiment data nahi hai. Pehle run_sentiment.py chalao.")
    st.stop()

st.sidebar.header("Filters")
platforms = st.sidebar.multiselect(
    "Platforms", sorted(df_all["platform"].unique()),
    default=sorted(df_all["platform"].unique()),
)
granularity = st.sidebar.radio("Timeline", ["Daily", "Weekly"])
freq = "D" if granularity == "Daily" else "W"
show_percent = st.sidebar.checkbox("Percentage dikhao", value=False)
st.sidebar.caption(
    "Note: X data (Sentiment140) 2009 ka hai, Telegram data live (2026) hai, "
    "isliye timelines mein dono alag dikhte hain."
)

df = df_all[df_all["platform"].isin(platforms)]
if df.empty:
    st.warning("Kam se kam ek platform chuno.")
    st.stop()

tab_over, tab_sent, tab_demo, tab_trend, tab_net = st.tabs(
    ["Overview", "Sentiment & Emotion", "Demographics", "Trends", "Network & Stance"]
)

# ================= TAB 1: Overview =================
with tab_over:
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Analyzed posts", f"{len(df):,}")
    c2.metric("Platforms", ", ".join(sorted(df["platform"].unique())))
    c3.metric("Date range", f"{df['created_at'].min().date()} to {df['created_at'].max().date()}")
    sarc_df = df.dropna(subset=["is_sarcastic"])
    c4.metric(
        "Sarcastic posts",
        f"{sarc_df['is_sarcastic'].mean() * 100:.1f}%" if len(sarc_df) else "n/a",
    )

    left, right = st.columns(2)
    with left:
        st.subheader("Overall sentiment")
        st.plotly_chart(
            px.pie(df, names="sentiment", color="sentiment", color_discrete_map=SENT_COLORS),
            use_container_width=True,
        )
    with right:
        st.subheader("Overall emotions")
        ec = df["emotion"].value_counts().reset_index()
        ec.columns = ["emotion", "count"]
        st.plotly_chart(px.bar(ec, x="emotion", y="count", color="emotion"),
                        use_container_width=True)

    st.subheader("Posts per platform")
    pc = df["platform"].value_counts().reset_index()
    pc.columns = ["platform", "posts"]
    st.plotly_chart(px.bar(pc, x="platform", y="posts", color="platform"),
                    use_container_width=True)

    st.markdown("**Reports (CSV)**")
    r1, r2 = st.columns(2)
    with r1:
        dl("Download Sentiment Analysis Report (posts)", df, "sentiment_report_posts.csv")
    with r2:
        summary = (df.groupby(["platform", "sentiment"]).size()
                   .reset_index(name="posts"))
        dl("Download Sentiment Summary", summary, "sentiment_summary.csv")

# ================= TAB 2: Sentiment & Emotion =================
with tab_sent:
    ylabel = "%" if show_percent else "Posts"

    st.subheader("Sentiment over time")
    sent_ts = (df.groupby([pd.Grouper(key="created_at", freq=freq), "sentiment"])
               .size().reset_index(name="count"))
    if show_percent:
        sent_ts["count"] = sent_ts["count"] / sent_ts.groupby("created_at")["count"].transform("sum") * 100
    st.plotly_chart(
        px.line(sent_ts, x="created_at", y="count", color="sentiment",
                color_discrete_map=SENT_COLORS, markers=True,
                labels={"created_at": "Date", "count": ylabel}),
        use_container_width=True,
    )
    dl("Download sentiment timeline (CSV)", sent_ts, "sentiment_timeline.csv")

    st.subheader("Emotions over time")
    emo_ts = (df.groupby([pd.Grouper(key="created_at", freq=freq), "emotion"])
              .size().reset_index(name="count"))
    if show_percent:
        emo_ts["count"] = emo_ts["count"] / emo_ts.groupby("created_at")["count"].transform("sum") * 100
    st.plotly_chart(
        px.area(emo_ts, x="created_at", y="count", color="emotion",
                labels={"created_at": "Date", "count": ylabel}),
        use_container_width=True,
    )
    dl("Download emotion timeline (CSV)", emo_ts, "emotion_timeline.csv")

    st.subheader("Sarcasm over time")
    sarc = df.dropna(subset=["is_sarcastic"])
    if sarc.empty:
        st.info("Sarcasm data nahi hai. python -m analysis.run_sarcasm chalao.")
    else:
        sarc_ts = (sarc.groupby(pd.Grouper(key="created_at", freq=freq))["is_sarcastic"]
                   .mean().mul(100).reset_index(name="sarcastic_pct"))
        st.plotly_chart(
            px.line(sarc_ts, x="created_at", y="sarcastic_pct", markers=True,
                    labels={"created_at": "Date", "sarcastic_pct": "Sarcastic %"}),
            use_container_width=True,
        )
        dl("Download sarcasm timeline (CSV)", sarc_ts, "sarcasm_timeline.csv")

# ================= TAB 3: Demographics =================
with tab_demo:
    demo_platform = st.selectbox("Platform", ["telegram", "x"], key="demo_platform")
    demo_df = load_demo(demo_platform)
    if demo_df.empty:
        st.info("Is platform ka data database mein nahi hai.")
    else:
        st.caption(
            f"{len(demo_df):,} posts | {demo_df['user_id'].nunique():,} users | "
            "sirf aggregate, anonymized. 5 se kam users wali categories hide hain."
        )
        lang = language_profile(demo_df)
        intr = interest_profile(demo_df)
        hourly = hourly_activity(demo_df)

        d1, d2 = st.columns(2)
        with d1:
            st.markdown("**Language**")
            if lang.empty:
                st.info("Language data is platform ke liye nahi hai.")
            else:
                st.plotly_chart(px.pie(lang, names="language", values="users"),
                                use_container_width=True)
        with d2:
            st.markdown("**Interests**")
            if intr.empty:
                st.info("Interest data kam hai.")
            else:
                st.plotly_chart(px.bar(intr, x="interest", y="users", color="interest"),
                                use_container_width=True)
        st.markdown("**Activity by hour (UTC)**")
        st.plotly_chart(px.bar(hourly, x="hour_utc", y="posts"),
                        use_container_width=True)

        st.markdown("**Demographic Analysis Report (CSV)**")
        e1, e2, e3 = st.columns(3)
        with e1:
            if not lang.empty:
                dl("Download language profile", lang, f"demographics_language_{demo_platform}.csv")
        with e2:
            if not intr.empty:
                dl("Download interest profile", intr, f"demographics_interests_{demo_platform}.csv")
        with e3:
            dl("Download hourly activity", hourly, f"demographics_hourly_{demo_platform}.csv")

# ================= TAB 4: Trends =================
with tab_trend:
    tr_platform = st.selectbox("Platform", ["telegram", "x"], key="trend_platform")
    counts, ppd = get_trend_data(tr_platform)
    if counts.empty:
        st.info("Is platform ke liye trend data nahi hai.")
    else:
        days = list(counts.index)
        sel_day = st.selectbox("Date chuno", days, index=len(days) - 1)

        rising = rising_terms(counts, ppd, sel_day)
        emerging = predict_rising(counts, ppd)

        t1, t2 = st.columns(2)
        with t1:
            st.markdown("**Top keywords (us din)**")
            top = counts.loc[sel_day].sort_values(ascending=False).head(15).reset_index()
            top.columns = ["keyword", "posts"]
            fig = px.bar(top, x="posts", y="keyword", orientation="h")
            fig.update_yaxes(autorange="reversed")
            st.plotly_chart(fig, use_container_width=True)
        with t2:
            st.markdown("**Rising keywords (pichle 7 din ke mukable)**")
            st.dataframe(rising, use_container_width=True)

        st.markdown("**Predicted emerging keywords (pichle 7 din ka slope)**")
        st.dataframe(emerging, use_container_width=True)

        st.markdown("**Trend Analysis Report (CSV)**")
        f1, f2 = st.columns(2)
        with f1:
            dl("Download rising keywords", rising, f"trend_rising_{tr_platform}_{sel_day}.csv")
        with f2:
            dl("Download emerging keywords", emerging, f"trend_emerging_{tr_platform}.csv")

        st.markdown("**Keyword timeline**")
        kw = st.multiselect("Keywords chuno", list(counts.columns),
                            default=[counts.sum().idxmax()])
        if kw:
            tl = (counts[kw].div(ppd, axis=0) * 1000).reset_index()
            tl = tl.rename(columns={"index": "date"}).melt(
                id_vars="date", var_name="keyword", value_name="per_1000_posts")
            st.plotly_chart(
                px.line(tl, x="date", y="per_1000_posts", color="keyword", markers=True),
                use_container_width=True,
            )

# ================= TAB 5: Network & Stance =================
with tab_net:
    st.subheader("Telegram: sentiment, stance aur influence")

    stance_df = load_stance()
    st.markdown("**Stance towards the Indian cricket team**")
    if stance_df.empty:
        st.info("Stance data nahi hai. python -m analysis.stance chalao.")
    else:
        cs = stance_df["stance"].value_counts().reset_index()
        cs.columns = ["stance", "posts"]
        s1, s2 = st.columns(2)
        with s1:
            st.plotly_chart(px.bar(cs, x="stance", y="posts", color="stance",
                                   color_discrete_map=STANCE_COLORS),
                            use_container_width=True)
        with s2:
            sts = (stance_df.groupby([pd.Grouper(key="created_at", freq="D"), "stance"])
                   .size().reset_index(name="posts"))
            st.plotly_chart(px.line(sts, x="created_at", y="posts", color="stance",
                                    color_discrete_map=STANCE_COLORS, markers=True),
                            use_container_width=True)
        dl("Download stance summary (CSV)", cs, "stance_summary.csv")

    st.markdown("**How sentiment spreads (reply chains)**")
    matrix, agreement, chance = reply_transitions()
    if matrix is None:
        st.info("Reply chains nahi mile.")
    else:
        k1, k2 = st.columns(2)
        k1.metric("Reply matches parent's sentiment", f"{agreement}%")
        k2.metric("Expected by pure chance", f"{chance}%")
        st.caption("Pehla number doosre se zyada hai to sentiment parent se reply tak phail raha hai.")
        st.plotly_chart(
            px.imshow(matrix, text_auto=True, color_continuous_scale="Blues",
                      labels=dict(x="Reply sentiment", y="Parent sentiment", color="%")),
            use_container_width=True,
        )
        dl("Download sentiment spread matrix (CSV)", matrix.reset_index(), "sentiment_spread_matrix.csv")

    H2, pr2, avg2 = get_tg_network()
    if H2 is None:
        st.info("Telegram network banane layak interactions nahi mile.")
    else:
        st.markdown("**Telegram network** (colour = user ka average sentiment: green positive, red negative)")
        net2 = Network(height="600px", width="100%", directed=True,
                       bgcolor="#0e1117", font_color="white", cdn_resources="in_line")
        mx = max(pr2.values())
        for node in H2.nodes:
            v = avg2.get(node, 0.0)
            color = "#2ecc71" if v > 0.2 else "#e74c3c" if v < -0.2 else "#95a5a6"
            net2.add_node(node, label=node[-4:], size=8 + 40 * (pr2[node] / mx),
                          color=color, title=f"avg sentiment: {v:.2f}")
        for u, v in H2.edges:
            net2.add_edge(u, v)
        show_graph(net2)

        st.markdown("**Top influencers (Telegram, PageRank)**")
        top_tg = (pd.Series(pr2).sort_values(ascending=False).head(10)
                  .reset_index())
        top_tg.columns = ["user (anonymized)", "pagerank"]
        st.dataframe(top_tg, use_container_width=True)
        dl("Download Telegram influencers (CSV)", top_tg, "network_influencers_telegram.csv")

    st.divider()
    st.subheader("X: @mention network (Sentiment140)")
    n_nodes, n_edges, inf_table, H, pr, comm = get_x_network()
    m1, m2 = st.columns(2)
    m1.metric("Users in network", f"{n_nodes:,}")
    m2.metric("Mention connections", f"{n_edges:,}")
    st.markdown("**Top influencers (PageRank)**")
    st.dataframe(inf_table, use_container_width=True)
    dl("Download X influencers (CSV)", inf_table, "network_influencers_x.csv")
    if H.number_of_nodes() > 0:
        net = Network(height="600px", width="100%", directed=True,
                      bgcolor="#0e1117", font_color="white", cdn_resources="in_line")
        max_pr = max(pr.values())
        for node in H.nodes:
            net.add_node(node, label=node, size=8 + 40 * (pr[node] / max_pr),
                         color=PALETTE[comm.get(node, 0) % len(PALETTE)],
                         title=f"{node}\nPageRank: {pr[node]:.5f}")
        for u, v in H.edges:
            net.add_edge(u, v)
        show_graph(net)