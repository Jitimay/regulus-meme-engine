"""Shared Plotly chart builders for Regulus Meme Engine."""

from __future__ import annotations

import numpy as np
import plotly.graph_objects as go

BASE_LAYOUT = dict(
    template="plotly_dark",
    plot_bgcolor="rgba(0,0,0,0)",
    paper_bgcolor="rgba(0,0,0,0)",
    font=dict(family="monospace", size=12),
    margin=dict(l=10, r=10, t=36, b=10),
    showlegend=True,
    legend=dict(orientation="h", y=-0.15),
)


def _styled(fig: go.Figure) -> go.Figure:
    """Apply the base layout to any figure."""
    fig.update_layout(**BASE_LAYOUT)
    return fig


def price_chart(price_curve: list[float], price_upper: list[float], price_lower: list[float], regime: str, exit_hour: int) -> go.Figure:
    """Build 24-hour price chart with confidence band and regime annotations."""
    hours = list(range(24))
    x_labels = [f"{h}h" for h in hours]
    line_color = {
        "bullish": "#44ff88",
        "pump_dump": "#ff4444",
        "bearish": "#ff4444",
        "flat": "#9ca3af",
    }.get(regime, "#9ca3af")
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=x_labels, y=price_upper, mode="lines", line=dict(width=0), showlegend=False, hoverinfo="skip"))
    fig.add_trace(
        go.Scatter(
            x=x_labels,
            y=price_lower,
            mode="lines",
            line=dict(width=0),
            fill="tonexty",
            fillcolor="rgba(148,163,184,0.10)",
            name="Confidence band",
            hoverinfo="skip",
        )
    )
    fig.add_trace(go.Scatter(x=x_labels, y=price_curve, mode="lines", line=dict(color=line_color, width=3), name="Predicted"))
    fig.add_vline(x=6, line_dash="dash", line_color="#facc15")
    fig.add_annotation(x=6, y=max(price_curve), text="viral peak", showarrow=True, arrowhead=2)
    if regime == "pump_dump":
        fig.add_vline(x=exit_hour, line_dash="dash", line_color="#fb923c")
        fig.add_annotation(x=exit_hour, y=max(price_curve) * 0.85, text="⚠ exit window", showarrow=True, arrowhead=2)
    fig.add_vrect(x0=0, x1=5, fillcolor="rgba(148,163,184,0.08)", line_width=0)
    fig.add_vrect(x0=6, x1=8, fillcolor="rgba(250,204,21,0.08)", line_width=0)
    fig.add_vrect(x0=9, x1=23, fillcolor="rgba(56,189,248,0.06)", line_width=0)
    fig.update_yaxes(title="% change", ticksuffix="%")
    fig.update_xaxes(title="Hour")
    fig.update_layout(title="24-hour price simulation")
    return _styled(fig)


def sentiment_chart(hype_curve: list[float], trust_curve: list[float], fear_curve: list[float]) -> go.Figure:
    """Render hype, trust, and fear lines in one sentiment panel."""
    hours = [f"{h}h" for h in range(24)]
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=hours, y=hype_curve, mode="lines", name="Hype", line=dict(color="#f59e0b", width=3), fill="tozeroy", fillcolor="rgba(245,158,11,0.15)"))
    fig.add_trace(go.Scatter(x=hours, y=trust_curve, mode="lines", name="Trust", line=dict(color="#14b8a6", width=2)))
    fig.add_trace(go.Scatter(x=hours, y=fear_curve, mode="lines", name="Fear", line=dict(color="#ef4444", width=2)))
    fig.update_yaxes(range=[0, 1], title="Sentiment score")
    fig.update_layout(title="Sentiment evolution")
    return _styled(fig)


def virality_chart(virality_curve: list[float], peak_mentions: int) -> go.Figure:
    """Render area chart for projected virality over 24 hours."""
    hours = [f"{h}h" for h in range(24)]
    arr = np.array(virality_curve)
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=hours, y=virality_curve, mode="lines", line=dict(color="#a855f7", width=3), fill="tozeroy", fillcolor="rgba(168,85,247,0.40)", name="Virality"))
    fig.add_annotation(x="6h", y=float(arr.max()), text=f"+{peak_mentions}% mentions at hour 6", showarrow=True, arrowhead=2)
    fig.update_layout(title="Virality projection")
    fig.update_yaxes(title="Mentions growth %")
    return _styled(fig)


def manipulation_gauge(risk_score: float, verdict: str) -> go.Figure:
    """Render compact risk gauge with threshold color bands."""
    fig = go.Figure(
        go.Indicator(
            mode="gauge+number",
            value=risk_score,
            title={"text": verdict},
            gauge={
                "axis": {"range": [0, 1]},
                "steps": [
                    {"range": [0, 0.4], "color": "rgba(34,197,94,0.35)"},
                    {"range": [0.4, 0.7], "color": "rgba(245,158,11,0.35)"},
                    {"range": [0.7, 1.0], "color": "rgba(239,68,68,0.35)"},
                ],
                "bar": {"color": "#f8fafc"},
            },
        )
    )
    fig.update_layout(width=250, height=220)
    return _styled(fig)


def backtest_chart(case: dict, simulation_result: dict) -> go.Figure:
    """Plot predicted vs approximate actual trajectory for a historical case."""
    hours = [f"{h}h" for h in range(24)]
    predicted = simulation_result.get("price_curve", [0.0] * 24)
    actual_peak_hour = case.get("actual_peak_hour") or 6
    actual_peak = case.get("actual_peak_change") or 0
    crash_hour = case.get("actual_crash_by_hour") or 23
    crash_pct = case.get("actual_crash_pct") if case.get("actual_crash_pct") is not None else actual_peak * 0.6
    actual = np.interp(np.arange(24), [0, min(actual_peak_hour, 23), min(crash_hour, 23), 23], [0, actual_peak, crash_pct, crash_pct])
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=hours, y=actual.tolist(), mode="lines", line=dict(color="#ffffff", dash="dash"), name="Actual"))
    fig.add_trace(go.Scatter(x=hours, y=predicted, mode="lines", line=dict(color="#38bdf8", width=3), name="Predicted"))
    fig.add_annotation(x="23h", y=max(max(actual), max(predicted)), text=f"Accuracy: {case.get('prediction_accuracy', 'n/a')}", showarrow=False)
    fig.update_layout(title=f"Backtest — {case['name']}")
    fig.update_yaxes(title="% change")
    return _styled(fig)
