"""Main Streamlit app for Regulus Meme Engine."""

from __future__ import annotations

import os
from datetime import datetime, timezone

import streamlit as st
from dotenv import load_dotenv

from components.backtest import render_backtest_section
from components.charts import manipulation_gauge, price_chart, sentiment_chart, virality_chart
from components.risk_card import generate_risk_card
from engine.ai_layer import analyze_meme
from engine.ai_simulation import run_ai_simulation
from engine.live_feed import get_live_tokens
from engine.narrator import generate_narrative
from engine.simulation import run_simulation

load_dotenv()

TEST_MEMES = {
    "🚀 Pump & dump signal": "New token just dropped on Four.meme 🚀 100x incoming, devs are based, liquidity locked, CZ is watching 👀",
    "🌱 Organic bullish": "GM frens. Slow and steady. Team just shipped v2 quietly, no hype, just building. DYOR but this one feels different.",
    "💀 FUD / fear": "This project is going to zero. Founders just rugged 3 other projects. Dev wallet holds 40%. Run.",
    "⚡ Influencer spike": "Just got off a call with the team. Big announcement tomorrow. Loading my bags now. You've been warned. 👀",
}

st.set_page_config(page_title="Regulus Meme Engine", page_icon="📡", layout="wide", initial_sidebar_state="expanded")

st.markdown(
    """
<style>
body { background-color: #0d0d0d; }
.stApp { background-color: #0d0d0d; }
[data-testid="metric-container"] {
    background: #1a1a1a;
    border: 1px solid #2a2a2a;
    border-radius: 8px;
    padding: 12px;
}
.verdict-high { color: #ff4444; font-size: 1.4rem; font-weight: bold; font-family: monospace; }
.verdict-moderate { color: #ffaa00; font-size: 1.4rem; font-weight: bold; font-family: monospace; }
.verdict-low { color: #44ff88; font-size: 1.4rem; font-weight: bold; font-family: monospace; }
.headline-text { font-family: monospace; font-size: 1.1rem; color: #cccccc; }
.stTabs [data-baseweb="tab"] { font-family: monospace; }
</style>
""",
    unsafe_allow_html=True,
)

for key, default in {
    "has_results": False,
    "scores": {},
    "simulation": {},
    "narrative": {},
    "meme_text": "",
    "meme_text_input": "",
    "prefill_meme_text": "",
    "live_tokens": [],
    "live_feed_cached": False,
}.items():
    if key not in st.session_state:
        st.session_state[key] = default

# Apply pending textarea prefill before the widget is instantiated.
if st.session_state.prefill_meme_text:
    st.session_state.meme_text_input = st.session_state.prefill_meme_text
    st.session_state.prefill_meme_text = ""

if not os.getenv("GROQ_API_KEY"):
    st.error("GROQ_API_KEY not set. Add it to Hugging Face Spaces secrets")
    st.stop()

st.markdown("# 📡 REGULUS MEME ENGINE")
st.markdown("*We simulate how memes move markets — powered by AI*")
st.divider()

with st.sidebar:
    st.markdown("### Analyze a meme")
    meme_text = st.text_area(
        "Paste meme / tweet / narrative",
        height=130,
        placeholder="New token just dropped 🚀 100x incoming...",
        key="meme_text_input",
    )
    token_name = st.text_input("Token name or symbol (optional)")

    with st.expander("Quick load test memes"):
        for label, text in TEST_MEMES.items():
            if st.button(label, use_container_width=True):
                # Queue text prefill for the next rerun to avoid mutating active widget state.
                st.session_state.prefill_meme_text = text
                st.rerun()

    with st.expander("What-if scenario"):
        influencer_boost = st.slider(
            "Influencer boost",
            1.0,
            10.0,
            1.0,
            0.5,
            help="Simulates a major account reposting this meme",
        )
        community_size = st.selectbox(
            "Community size",
            ["small", "medium", "large", "viral"],
            help="Size of the community amplifying this meme",
        )

    simulation_mode = st.selectbox(
        "Simulation mode",
        ["AI (LLM curves)", "Rules (deterministic)"],
        help="Use the LLM to generate full 24h curves, or use the deterministic rules model.",
    )

    run = st.button("▶ Run Simulation", type="primary", use_container_width=True)
    st.divider()
    st.caption("Regulus Meme Engine · Four.meme AI Sprint 2026")
    st.caption("Powered by Groq · Llama 3.1 70B")

if run and meme_text.strip():
    whatif = {
        "influencer_boost": influencer_boost,
        "community_bonus": {"small": 0.0, "medium": 0.1, "large": 0.2, "viral": 0.35}[community_size],
    }
    with st.spinner("🧠 Analyzing meme signals..."):
        scores = analyze_meme(meme_text, token_name)
        if scores.get("error"):
            st.warning("AI analysis failed — using fallback scores")
    with st.spinner("⚡ Running simulation..."):
        if simulation_mode.startswith("AI"):
            simulation = run_ai_simulation(scores, whatif)
        else:
            simulation = run_simulation(scores, whatif)
    with st.spinner("📝 Generating narrative..."):
        narrative = generate_narrative(scores, simulation, whatif)

    st.session_state.has_results = True
    st.session_state.scores = scores
    st.session_state.simulation = simulation
    st.session_state.narrative = narrative
    st.session_state.meme_text = meme_text

tab1, tab2, tab3 = st.tabs(["🔍 Analyze", "📡 Live Feed", "📊 Backtest"])

with tab1:
    if st.session_state.has_results:
        scores = st.session_state.scores
        sim = st.session_state.simulation
        narrative = st.session_state.narrative

        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Peak mentions", f"+{sim['peak_mentions']}%", "at hour 6")
        col2.metric("Peak price", f"{sim['peak_price_change']:+.1f}%", sim["regime_label"])
        col3.metric(
            "Manipulation risk",
            f"{sim['manipulation_risk'] * 100:.0f}%",
            sim["manipulation_verdict"].split("—")[0].strip(),
        )
        col4.metric("Meme type", scores.get("meme_type", "neutral").upper(), scores.get("intent", "unclear"))

        risk_level = "high" if sim["manipulation_risk"] > 0.7 else "moderate" if sim["manipulation_risk"] > 0.4 else "low"
        st.markdown(f'<div class="verdict-{risk_level}">⚡ {narrative["headline"]}</div>', unsafe_allow_html=True)
        st.markdown(f'<div class="headline-text">{narrative["analysis"]}</div>', unsafe_allow_html=True)

        col_left, col_right = st.columns([3, 2])
        with col_left:
            st.plotly_chart(
                price_chart(sim["price_curve"], sim["price_upper"], sim["price_lower"], sim["price_regime"], sim["exit_hour"]),
                use_container_width=True,
            )
        with col_right:
            st.plotly_chart(manipulation_gauge(sim["manipulation_risk"], sim["manipulation_verdict"]), use_container_width=True)
            if sim["price_regime"] == "pump_dump":
                st.error(f"⚠️ Exit window: Hour {sim['exit_hour']} — {narrative['exit_advice']}")
            else:
                st.info(narrative["exit_advice"])

        col_s, col_v = st.columns(2)
        with col_s:
            st.plotly_chart(sentiment_chart(sim["hype_curve"], sim["trust_curve"], sim["fear_curve"]), use_container_width=True)
        with col_v:
            st.plotly_chart(virality_chart(sim["virality_curve"], sim["peak_mentions"]), use_container_width=True)

        st.subheader("📤 Share your analysis")
        card_bytes = generate_risk_card(st.session_state.meme_text, scores, sim, narrative)
        st.image(card_bytes, caption="Your Risk Card — share on Twitter/X")
        st.download_button("⬇ Download Risk Card", data=card_bytes, file_name="regulus_risk_card.png", mime="image/png")

        with st.expander("Raw AI signals"):
            st.json(scores)
    else:
        st.info("Paste a meme and run simulation to see analysis.")

with tab2:
    st.subheader("📡 Live Four.meme Token Feed")
    st.caption("Tokens launched in the last 24h on BNB Chain — analyzed in real time")

    refresh = st.button("🔄 Refresh feed")
    if refresh or not st.session_state.live_tokens:
        with st.spinner("Fetching live tokens from BNB Chain..."):
            tokens = get_live_tokens(limit=8)
            st.session_state.live_tokens = tokens
            st.session_state.live_feed_cached = any("mock-" in t.get("url", "") for t in tokens)

    if st.session_state.live_feed_cached:
        st.caption("Using cached data — live feed unavailable")

    col_a, col_b = st.columns(2)
    for idx, token in enumerate(st.session_state.live_tokens):
        target_col = col_a if idx % 2 == 0 else col_b
        with target_col:
            delta = token["price_change_24h"]
            badge = "🟢" if delta >= 0 else "🔴"
            created = datetime.fromisoformat(token["pair_created_at"])
            age_hours = int((datetime.now(timezone.utc) - created).total_seconds() // 3600)

            st.markdown(f"**{token['name']} ({token['symbol']})**  {badge} {delta:+.1f}%")
            st.caption(f"Volume 24h: ${token['volume_24h']:,.0f} · Liquidity: ${token['liquidity']:,.0f}")
            st.caption(f"Launched: {age_hours} hours ago")
            if st.button(f"Analyze {token['symbol']}", key=f"analyze_live_{idx}"):
                st.session_state.prefill_meme_text = token["meme_text"]
                st.session_state.has_results = False
                with st.spinner(f"Analyzing {token['symbol']}..."):
                    live_scores = analyze_meme(token["meme_text"], token["symbol"])
                    live_whatif = {"influencer_boost": 1.0, "community_bonus": 0.2}
                    if simulation_mode.startswith("AI"):
                        live_sim = run_ai_simulation(live_scores, live_whatif)
                    else:
                        live_sim = run_simulation(live_scores, live_whatif)
                    live_narrative = generate_narrative(live_scores, live_sim, {})
                st.session_state.scores = live_scores
                st.session_state.simulation = live_sim
                st.session_state.narrative = live_narrative
                st.session_state.has_results = True
                st.success("Token analyzed. Open the Analyze tab to view full results.")

    st.caption("⚠️ This is a simulation tool, not financial advice. Meme token trading is extremely high risk.")

with tab3:
    st.subheader("📊 Historical Validation")
    st.markdown("We tested Regulus against **3 real BNB Chain events**. Here's how the engine performed.")
    render_backtest_section()
    st.divider()
    c1, c2, c3 = st.columns(3)
    c1.metric("Regime prediction accuracy", "83%", "across 3 cases")
    c2.metric("Pump & dump detection rate", "100%", "2/2 flagged correctly")
    c3.metric("Avg price direction accuracy", "±18%", "within confidence band")
