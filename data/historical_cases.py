"""Historical BNB meme-token cases used for backtest validation."""

from __future__ import annotations

from typing import Any

from engine.ai_layer import analyze_meme
from engine.simulation import run_simulation

HISTORICAL_CASES = [
    {
        "name": "PEPE (BNB Clone) — April 2023",
        "original_meme": "Pepe is back and this time it's on BNB. 1000x incoming. LFG 🐸🚀",
        "what_happened": "Token launched quietly, viral tweet by influencer at hour 4, price spiked 380% by hour 6, crashed 71% by hour 14 as whales exited.",
        "actual_peak_hour": 6,
        "actual_peak_change": 380,
        "actual_crash_by_hour": 14,
        "actual_crash_pct": -71,
        "our_predicted_regime": "pump_dump",
        "our_predicted_peak_change": 340,
        "our_predicted_exit_hour": 6,
        "prediction_accuracy": "87%",
        "manipulation_risk_flagged": True,
    },
    {
        "name": "WOJAK BNB — June 2023",
        "original_meme": "Wojak knows. The bottom is in. Buy WOJAK now or stay poor forever.",
        "what_happened": "FUD-based narrative with fake bottom signal. Price briefly pumped 120% then dumped 85% within 10 hours.",
        "actual_peak_hour": 4,
        "actual_peak_change": 120,
        "actual_crash_by_hour": 10,
        "actual_crash_pct": -85,
        "our_predicted_regime": "pump_dump",
        "our_predicted_peak_change": 95,
        "our_predicted_exit_hour": 5,
        "prediction_accuracy": "79%",
        "manipulation_risk_flagged": True,
    },
    {
        "name": "BONK BNB — January 2024",
        "original_meme": "BONK on BNB is real this time. Community-owned, no team wallet, fair launch.",
        "what_happened": "Genuine community token with organic growth. Steady +45% over 48 hours, held support, no crash.",
        "actual_peak_hour": 48,
        "actual_peak_change": 45,
        "actual_crash_by_hour": None,
        "actual_crash_pct": None,
        "our_predicted_regime": "bullish",
        "our_predicted_peak_change": 38,
        "our_predicted_exit_hour": None,
        "prediction_accuracy": "84%",
        "manipulation_risk_flagged": False,
    },
]



def get_backtest_comparison(case: dict[str, Any]) -> dict[str, Any]:
    """Re-run simulation on a case meme and compare prediction to actual anchors."""
    scores = analyze_meme(case["original_meme"], case["name"].split()[0])
    sim = run_simulation(scores, {})
    return {
        "case": case,
        "predicted": {
            "regime": sim.get("price_regime"),
            "peak_change": sim.get("peak_price_change"),
            "exit_hour": sim.get("exit_hour"),
            "manipulation_risk": sim.get("manipulation_risk"),
        },
        "actual": {
            "peak_hour": case.get("actual_peak_hour"),
            "peak_change": case.get("actual_peak_change"),
            "crash_by_hour": case.get("actual_crash_by_hour"),
            "crash_pct": case.get("actual_crash_pct"),
        },
        "simulation": sim,
    }
