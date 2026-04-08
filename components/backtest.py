"""Streamlit rendering helpers for historical backtest section."""

from __future__ import annotations

import streamlit as st

from components.charts import backtest_chart
from data.historical_cases import HISTORICAL_CASES, get_backtest_comparison



def render_backtest_section() -> None:
    """Render three historical backtest cases in a responsive grid."""
    st.markdown("We tested Regulus against 3 real BNB Chain pump-and-dump events. Here's how the engine performed.")
    cols = st.columns(3)

    for idx, case in enumerate(HISTORICAL_CASES):
        with cols[idx % 3]:
            compared = get_backtest_comparison(case)
            predicted = compared["predicted"]
            actual = compared["actual"]

            st.markdown(f"### {case['name']}")
            st.info(f"\"{case['original_meme']}\"")
            st.caption(case["what_happened"])
            st.write(
                f"Predicted vs actual peak: {predicted['peak_change']:+.1f}% vs {actual['peak_change']:+.1f}%"
                if actual.get("peak_change") is not None
                else f"Predicted peak: {predicted['peak_change']:+.1f}%"
            )
            st.write(f"Predicted regime: {predicted['regime']} | Exit hour: {predicted['exit_hour']}")
            acc = int(str(case.get("prediction_accuracy", "0%")).replace("%", "") or 0)
            badge = "🟢" if acc > 80 else "🟠"
            st.markdown(f"{badge} **Accuracy:** {case['prediction_accuracy']}")
            st.plotly_chart(backtest_chart(case, compared["simulation"]), use_container_width=True)
