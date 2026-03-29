"""
Shared Success Discovery Station
Micro-Influencer Lead Generation Platform
Powered by Apify Instagram Scrapers
"""

import streamlit as st
import pandas as pd
from apify_client import ApifyClient
from datetime import datetime, timedelta
import io
import re

# ─── Page Configuration ───────────────────────────────────────────────────────

st.set_page_config(
    page_title="Shared Success Discovery Station",
    page_icon="✦",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ─── Custom CSS Theme (Magenta / Purple / Teal) ───────────────────────────────

st.markdown("""
<style>
    /* App background */
    .stApp, section[data-testid="stMain"] {
        background: linear-gradient(135deg, #0a0014 0%, #080808 50%, #001414 100%) !important;
        color: #e0e0e0 !important;
    }

    /* Hide default Streamlit branding */
    #MainMenu, footer { visibility: hidden; }

    /* Title */
    .app-title {
        font-size: 2.4rem;
        font-weight: 800;
        background: linear-gradient(90deg, #FF00FF 0%, #800080 50%, #00f2ff 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        text-align: center;
        letter-spacing: 4px;
        padding: 14px 0 4px 0;
        text-transform: uppercase;
    }
    .subtitle {
        text-align: center;
        color: #00f2ff;
        font-size: 0.82rem;
        letter-spacing: 5px;
        text-transform: uppercase;
        margin-bottom: 18px;
        opacity: 0.75;
    }

    /* Divider */
    .divider {
        height: 2px;
        background: linear-gradient(90deg, transparent, #FF00FF 30%, #00f2ff 70%, transparent);
        margin: 22px 0;
        border: none;
    }

    /* Metric cards */
    .metric-container {
        background: rgba(255, 0, 255, 0.07);
        border: 1px solid rgba(255, 0, 255, 0.35);
        border-radius: 12px;
        padding: 18px 12px;
        text-align: center;
        transition: border-color 0.3s, box-shadow 0.3s;
        min-height: 100px;
    }
    .metric-container:hover {
        border-color: #00f2ff;
        box-shadow: 0 0 18px rgba(0, 242, 255, 0.18);
    }
    .metric-value {
        font-size: 1.85rem;
        font-weight: 800;
        color: #FF00FF;
        line-height: 1.1;
    }
    .metric-label {
        font-size: 0.7rem;
        color: #00f2ff;
        text-transform: uppercase;
        letter-spacing: 2px;
        margin-top: 6px;
    }

    /* Buttons */
    .stButton > button {
        background: linear-gradient(135deg, #FF00FF 0%, #800080 100%) !important;
        color: white !important;
        border: none !important;
        border-radius: 30px !important;
        padding: 13px 40px !important;
        font-weight: 700 !important;
        font-size: 0.95rem !important;
        letter-spacing: 2px !important;
        text-transform: uppercase !important;
        box-shadow: 0 0 18px rgba(255, 0, 255, 0.35) !important;
        transition: all 0.3s ease !important;
        width: 100% !important;
    }
    .stButton > button:hover {
        background: linear-gradient(135deg, #00f2ff 0%, #800080 100%) !important;
        box-shadow: 0 0 28px rgba(0, 242, 255, 0.55) !important;
    }

    /* Sidebar */
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #0f0022 0%, #001a1a 100%) !important;
        border-right: 1px solid rgba(128, 0, 128, 0.45) !important;
    }
    [data-testid="stSidebar"] label,
    [data-testid="stSidebar"] p {
        color: #ccc !important;
        font-size: 0.83rem !important;
    }

    /* Inputs */
    input, textarea {
        background: rgba(0, 242, 255, 0.05) !important;
        border: 1px solid rgba(0, 242, 255, 0.28) !important;
        color: #e0e0e0 !important;
        border-radius: 8px !important;
    }

    /* Status boxes */
    .status-box {
        background: rgba(0, 242, 255, 0.05);
        border-left: 4px solid #00f2ff;
        padding: 10px 16px;
        border-radius: 0 8px 8px 0;
        margin: 8px 0;
        font-size: 0.88rem;
        color: #00f2ff;
    }
    .warn-box {
        background: rgba(255, 0, 255, 0.05);
        border-left: 4px solid #FF00FF;
        padding: 10px 16px;
        border-radius: 0 8px 8px 0;
        margin: 8px 0;
        font-size: 0.88rem;
        color: #FF00FF;
    }

    /* Download button override */
    [data-testid="stDownloadButton"] > button {
        background: linear-gradient(135deg, #00f2ff 0%, #800080 100%) !important;
        color: #000 !important;
        font-weight: 800 !important;
        box-shadow: 0 0 18px rgba(0, 242, 255, 0.4) !important;
    }
</style>
""", unsafe_allow_html=True)


# ─── Calculation Helpers ──────────────────────────────────────────────────────

def revenue_projection(followers: int) -> float:
    """(Followers × 0.04 × 3) × 0.015 × 97"""
    return (followers * 0.04 * 3) * 0.015 * 97


def engagement_rate(avg_likes: float, avg_comments: float, followers: int) -> float:
    if followers == 0:
        return 0.0
    return round(((avg_likes + avg_comments) / followers) * 100, 2)


def parse_posts(posts: list) -> dict:
    """Derive metrics from a list of post objects."""
    if not posts:
        return {
            "avg_likes": 0, "avg_comments": 0, "total_likes": 0,
            "total_comments": 0, "posting_frequency": 0,
            "top_post_type": "N/A", "reels": 0, "carousels": 0, "images": 0
        }

    likes = [p.get("likesCount") or p.get("likes", 0) or 0 for p in posts]
    comments = [p.get("commentsCount") or p.get("comments", 0) or 0 for p in posts]

    # Categorise post types
    reels, carousels, images = 0, 0, 0
    for p in posts:
        ptype = (p.get("type") or "").lower()
        product = (p.get("productType") or "").lower()
        media_urls = p.get("images") or p.get("displayUrl") or []
        if "video" in ptype or "clip" in product or "reel" in product:
            reels += 1
        elif "sidecar" in ptype or (isinstance(media_urls, list) and len(media_urls) > 1):
            carousels += 1
        else:
            images += 1

    # Posting frequency — posts per week over last 30 days
    posting_frequency = 0.0
    dates = []
    for p in posts:
        ts = p.get("timestamp") or p.get("takenAtTimestamp")
        if ts:
            try:
                dt = (
                    datetime.fromtimestamp(int(ts))
                    if isinstance(ts, (int, float))
                    else datetime.fromisoformat(str(ts).replace("Z", "").split("+")[0])
                )
                dates.append(dt)
            except Exception:
                pass
    if dates:
        cutoff = datetime.now() - timedelta(days=30)
        recent = [d for d in dates if d >= cutoff]
        posting_frequency = round(len(recent) / 4.33, 1)

    top = max([("Reels", reels), ("Carousels", carousels), ("Images", images)], key=lambda x: x[1])[0]

    return {
        "avg_likes": round(sum(likes) / len(likes), 0),
        "avg_comments": round(sum(comments) / len(comments), 0),
        "total_likes": sum(likes),
        "total_comments": sum(comments),
        "posting_frequency": posting_frequency,
        "top_post_type": top,
        "reels": reels,
        "carousels": carousels,
        "images": images,
    }


def extract_contact(profile: dict) -> dict:
    email = (
        profile.get("businessEmail") or
        profile.get("publicEmail") or
        profile.get("email") or ""
    )
    phone = (
        profile.get("businessPhoneNumber") or
        profile.get("publicPhoneNumber") or
        profile.get("contactPhoneNumber") or ""
    )
    bio = profile.get("biography") or profile.get("bio") or ""
    if not email and bio:
        found = re.findall(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b', bio)
        if found:
            email = found[0]
    return {"email": email or "N/A", "phone": phone or "N/A"}


# ─── Apify Runner ─────────────────────────────────────────────────────────────

def run_actor(client: ApifyClient, actor_id: str, run_input: dict, log_area) -> list:
    log_area.markdown(f'<div class="status-box">⚡ Launching <strong>{actor_id}</strong>…</div>', unsafe_allow_html=True)
    try:
        run = client.actor(actor_id).call(run_input=run_input, timeout_secs=360)
        items = list(client.dataset(run["defaultDatasetId"]).iterate_items())
        log_area.markdown(
            f'<div class="status-box">✓ <strong>{actor_id}</strong> finished — {len(items)} records returned.</div>',
            unsafe_allow_html=True
        )
        return items
    except Exception as exc:
        log_area.markdown(
            f'<div class="warn-box">⚠ <strong>{actor_id}</strong> error: {exc}</div>',
            unsafe_allow_html=True
        )
        return []


# ─── App Entry Point ──────────────────────────────────────────────────────────

def main():
    # Header
    st.markdown('<div class="app-title">✦ Shared Success Discovery Station ✦</div>', unsafe_allow_html=True)
    st.markdown('<div class="subtitle">Micro-Influencer Intelligence Platform</div>', unsafe_allow_html=True)
    st.markdown('<hr class="divider">', unsafe_allow_html=True)

    # ── Sidebar ──────────────────────────────────────────────────────────────────
    with st.sidebar:
        st.markdown("### ⚙ API Configuration")
        api_token = st.text_input(
            "Apify API Token",
            type="password",
            placeholder="apify_api_...",
            help="Your Apify API key — never shared or stored."
        )

        st.markdown("---")
        st.markdown("### 🎯 Search Parameters")
        hashtags_raw = st.text_area(
            "Hashtags / Keywords (one per line)",
            placeholder="fitness\nwellness\nyoga\nlifestylecoach",
            height=130,
            help="Enter hashtags with or without the # symbol."
        )

        st.markdown("### 📊 Follower Range")
        col_a, col_b = st.columns(2)
        with col_a:
            min_f = st.number_input("Min", value=20000, step=1000, min_value=0)
        with col_b:
            max_f = st.number_input("Max", value=125000, step=1000, min_value=0)

        max_audit = st.slider(
            "Max Profiles to Deep-Audit",
            min_value=5, max_value=100, value=20, step=5,
            help="Profiles that pass the follower filter get a full 15-post audit."
        )

        st.markdown("---")
        launch = st.button("🚀  LAUNCH DISCOVERY", use_container_width=True)

    # ── Landing State (no run yet) ────────────────────────────────────────────────
    if not launch:
        c1, c2, c3 = st.columns(3)
        for col, title, body in [
            (c1, "Phase 1 · Discovery",   "Searches hashtags to surface accounts in your niche."),
            (c2, "Phase 2 · Deep Audit",  "Pulls last 15 posts, engagement data & contact info."),
            (c3, "Phase 3 · Analytics",   "Calculates engagement rate, frequency & revenue potential."),
        ]:
            with col:
                st.markdown(f"""
                <div class="metric-container">
                    <div class="metric-value" style="font-size:1.1rem">{title}</div>
                    <p style="color:#aaa;font-size:0.8rem;margin-top:10px">{body}</p>
                </div>""", unsafe_allow_html=True)

        st.markdown('<hr class="divider">', unsafe_allow_html=True)
        st.markdown("### 💰 Revenue Projection Formula")
        cx, cy = st.columns(2)
        with cx:
            st.markdown("""
            <div class="metric-container">
                <code style="color:#00f2ff;font-size:0.9rem">
                    (Followers × 0.04 × 3) × 0.015 × $97
                </code>
                <div style="color:#aaa;font-size:0.78rem;margin-top:10px">
                    4% conversion rate · 3-touch sequence · 1.5% platform fee · $97 offer price
                </div>
            </div>""", unsafe_allow_html=True)
        with cy:
            ex = revenue_projection(50000)
            st.markdown(f"""
            <div class="metric-container">
                <div class="metric-value">50K Followers</div>
                <div class="metric-label" style="color:#FF00FF;font-size:1rem">
                    = ${ex:,.2f} projected
                </div>
            </div>""", unsafe_allow_html=True)
        return

    # ── Validation ────────────────────────────────────────────────────────────────
    if not api_token.strip():
        st.error("Enter your Apify API Token in the sidebar to continue.")
        return
    if not hashtags_raw.strip():
        st.error("Enter at least one hashtag in the sidebar.")
        return

    hashtags = [h.strip().lstrip("#") for h in hashtags_raw.strip().splitlines() if h.strip()]
    client = ApifyClient(api_token.strip())

    log_placeholder = st.empty()
    progress = st.progress(0)

    # ══ PHASE 1 — Discovery ═══════════════════════════════════════════════════════
    st.markdown("## 🔍 Phase 1 — Hashtag Discovery")

    discovery_input = {
        "directUrls": [f"https://www.instagram.com/explore/tags/{h}/" for h in hashtags],
        "resultsType": "posts",
        "resultsLimit": 300,
    }

    with st.spinner("Scanning Instagram hashtags…"):
        raw_posts = run_actor(client, "apify/instagram-scraper", discovery_input, log_placeholder)

    progress.progress(25)

    if not raw_posts:
        st.warning("Discovery returned no posts. Verify your hashtags and API token.")
        return

    # Deduplicate profiles from posts
    seen: dict = {}
    for post in raw_posts:
        handle = post.get("ownerUsername") or (post.get("owner") or {}).get("username", "")
        if not handle or handle in seen:
            continue
        f_count = (
            post.get("ownerFollowersCount") or
            (post.get("owner") or {}).get("followersCount", 0) or 0
        )
        seen[handle] = {
            "username": handle,
            "followers": f_count,
            "full_name": post.get("ownerFullName") or (post.get("owner") or {}).get("fullName", ""),
        }

    # Filter by follower range (keep unknowns for deep audit)
    qualified   = {k: v for k, v in seen.items() if min_f <= v["followers"] <= max_f}
    no_data     = {k: v for k, v in seen.items() if v["followers"] == 0}

    log_placeholder.markdown(f"""
    <div class="status-box">
        ✓ {len(raw_posts):,} posts scanned →
        <strong>{len(seen):,}</strong> unique profiles →
        <strong>{len(qualified):,}</strong> within {min_f:,}–{max_f:,} follower range
    </div>""", unsafe_allow_html=True)

    audit_list = list(qualified.keys())
    if len(audit_list) < max_audit:
        audit_list += list(no_data.keys())[: max_audit - len(audit_list)]
    audit_list = audit_list[:max_audit]

    if not audit_list:
        st.warning(f"No profiles found in the {min_f:,}–{max_f:,} range. Try broader hashtags or a wider follower range.")
        return

    progress.progress(40)

    # ══ PHASE 2 — Deep Profile Audit ═════════════════════════════════════════════
    st.markdown("## 🔬 Phase 2 — Deep Profile Audit")

    profile_input = {
        "usernames": audit_list,
        "resultsLimit": 15,
    }

    with st.spinner(f"Auditing {len(audit_list)} profiles — this takes 2–5 minutes…"):
        profiles = run_actor(client, "apify/instagram-profile-scraper", profile_input, log_placeholder)

    progress.progress(75)

    if not profiles:
        st.warning("Profile scraper returned no results. Accounts may be private, or check that the actor is configured in your Apify console.")
        return

    # ══ PHASE 3 — Processing & Analytics ═════════════════════════════════════════
    st.markdown("## ⚙ Phase 3 — Processing & Analytics")

    rows = []
    for p in profiles:
        handle = p.get("username") or p.get("handle") or ""
        if not handle:
            continue

        followers = p.get("followersCount") or p.get("followers") or 0

        # Re-apply follower filter now that we have accurate counts
        if followers > 0 and not (min_f <= followers <= max_f):
            continue

        posts    = p.get("latestPosts") or p.get("posts") or []
        metrics  = parse_posts(posts)
        contact  = extract_contact(p)
        eng      = engagement_rate(metrics["avg_likes"], metrics["avg_comments"], followers)
        rev      = revenue_projection(followers)

        rows.append({
            "Handle":                   f"@{handle}",
            "Profile URL":              f"https://instagram.com/{handle}",
            "Full Name":                p.get("fullName") or p.get("name") or "",
            "Followers":                followers,
            "Following":                p.get("followingCount") or 0,
            "Total Posts":              p.get("postsCount") or 0,
            "Engagement Rate (%)":      eng,
            "Post Frequency (wk)":      metrics["posting_frequency"],
            "Avg Likes":                int(metrics["avg_likes"]),
            "Avg Comments":             int(metrics["avg_comments"]),
            "Total Likes (15 posts)":   metrics["total_likes"],
            "Total Comments (15 posts)":metrics["total_comments"],
            "Top Post Type":            metrics["top_post_type"],
            "Reels":                    metrics["reels"],
            "Carousels":                metrics["carousels"],
            "Images":                   metrics["images"],
            "Email":                    contact["email"],
            "Phone":                    contact["phone"],
            "Bio":                      (p.get("biography") or "")[:100],
            "Revenue Projection ($)":   round(rev, 2),
        })

    progress.progress(100)

    if not rows:
        st.warning("No leads matched the criteria after deep audit.")
        return

    df = pd.DataFrame(rows).sort_values("Engagement Rate (%)", ascending=False).reset_index(drop=True)

    # ── Summary Metrics ─────────────────────────────────────────────────────────
    st.markdown('<hr class="divider">', unsafe_allow_html=True)
    st.markdown("## ✦ Lead Intelligence Summary")

    m1, m2, m3, m4, m5 = st.columns(5)
    summary = [
        (m1, str(len(df)),                              "Qualified Leads"),
        (m2, f"{df['Engagement Rate (%)'].mean():.2f}%","Avg Engagement"),
        (m3, f"${df['Revenue Projection ($)'].sum():,.0f}", "Total Rev. Potential"),
        (m4, f"{df['Followers'].mean():,.0f}",           "Avg Followers"),
        (m5, str(len(df[df['Email'] != 'N/A'])),         "Leads with Email"),
    ]
    for col, val, lbl in summary:
        with col:
            st.markdown(f"""
            <div class="metric-container">
                <div class="metric-value">{val}</div>
                <div class="metric-label">{lbl}</div>
            </div>""", unsafe_allow_html=True)

    st.markdown('<hr class="divider">', unsafe_allow_html=True)

    # ── Lead Dashboard Table ──────────────────────────────────────────────────────
    st.markdown("## 📋 Qualified Lead Dashboard")

    dashboard_cols = [
        "Handle", "Followers", "Engagement Rate (%)", "Post Frequency (wk)",
        "Top Post Type", "Avg Likes", "Avg Comments", "Email", "Phone",
        "Revenue Projection ($)"
    ]

    styled = (
        df[dashboard_cols]
        .style
        .format({
            "Followers":              "{:,.0f}",
            "Engagement Rate (%)":    "{:.2f}%",
            "Avg Likes":              "{:,.0f}",
            "Avg Comments":           "{:,.0f}",
            "Revenue Projection ($)": "${:,.2f}",
        })
        .bar(
            subset=["Engagement Rate (%)", "Revenue Projection ($)"],
            color="#800080"
        )
    )
    st.dataframe(styled, use_container_width=True, height=520)

    # ── Full Data Expander ────────────────────────────────────────────────────────
    with st.expander("📂 View Full Data (all columns)"):
        st.dataframe(df, use_container_width=True)

    # ── Revenue Bar Chart ─────────────────────────────────────────────────────────
    st.markdown("## 💰 Revenue Projection by Handle")
    chart_data = df[["Handle", "Revenue Projection ($)"]].head(20).set_index("Handle")
    st.bar_chart(chart_data)

    # ── Post Type Breakdown ───────────────────────────────────────────────────────
    st.markdown("## 🎬 Post Type Mix (top 20 accounts)")
    mix = df[["Handle", "Reels", "Carousels", "Images"]].head(20).set_index("Handle")
    st.bar_chart(mix)

    # ── CSV Download ──────────────────────────────────────────────────────────────
    st.markdown('<hr class="divider">', unsafe_allow_html=True)
    _, dl_col, _ = st.columns([1, 2, 1])
    with dl_col:
        buf = io.StringIO()
        df.to_csv(buf, index=False)
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        st.download_button(
            label="⬇  DOWNLOAD QUALIFIED LEADS CSV",
            data=buf.getvalue(),
            file_name=f"shared_success_leads_{ts}.csv",
            mime="text/csv",
            use_container_width=True,
        )

    log_placeholder.markdown(
        f'<div class="status-box">✅ Complete — <strong>{len(df)}</strong> qualified leads ready for outreach.</div>',
        unsafe_allow_html=True
    )


if __name__ == "__main__":
    main()
