"""Rule-based simulation engine for meme-driven market dynamics."""

from __future__ import annotations

from typing import Any

import numpy as np



def _clamp01(value: float) -> float:
    """Clamp numeric value to [0, 1]."""
    return max(0.0, min(1.0, float(value)))



def _smooth(values: np.ndarray, window: int = 3) -> np.ndarray:
    """Apply lightweight moving-average smoothing for natural curves."""
    kernel = np.ones(window) / window
    return np.convolve(values, kernel, mode="same")



def _price_curve_from_regime(regime: str, seed: int = 42) -> np.ndarray:
    """Build a 24-point price curve for a given regime and smooth it."""
    hours = np.arange(24)

    if regime == "pump_dump":
        key_x = [0, 3, 5, 7, 11, 16, 23]
        key_y = [0, 18, 40, 40, -8, -55, -35]
        curve = np.interp(hours, key_x, key_y)
    elif regime == "bullish":
        # S-curve growth, then stabilization near +25%.
        x = np.linspace(-4, 4, 24)
        curve = 25 / (1 + np.exp(-x))
        curve = curve - curve[0]
        curve[14:] = 25
    elif regime == "bearish":
        key_x = [0, 3, 8, 14, 20, 23]
        key_y = [0, -10, -30, -24, -18, -15]
        curve = np.interp(hours, key_x, key_y)
    else:
        rng = np.random.default_rng(seed)
        walk = np.cumsum(rng.normal(0, 1.0, 24))
        curve = np.clip(walk - walk.mean(), -5, 5)

    return _smooth(curve, window=3)



def _virality_curve(hype: float, viral: float) -> tuple[list[float], int]:
    """Generate 24-hour virality with exponential rise and log decay."""
    base = viral * hype
    if hype > 0.8:
        peak = base * 400
    elif hype > 0.5:
        peak = base * 180
    else:
        peak = base * 60

    rise_hours = np.arange(0, 7)
    rise = np.exp(rise_hours / 2.0)
    rise = rise / rise[-1]

    decay_hours = np.arange(0, 18)
    decay = 1 - np.log1p(decay_hours) / np.log1p(17)
    decay = np.clip(decay, 0.08, 1.0)

    curve = np.concatenate([rise, decay[1:]]) * max(peak, 1)
    return curve.round(2).tolist(), int(peak)



def _sentiment_curves(hype: float, trust: float, fear: float, virality_curve: list[float], regime: str) -> tuple[list[float], list[float], list[float]]:
    """Create hype/trust/fear trajectories aligned to regime behavior."""
    hours = np.arange(24)
    virality = np.array(virality_curve, dtype=float)
    virality_norm = virality / max(float(np.max(virality)), 1.0)

    # Hype peaks near hour 5 and then follows virality decay.
    peak_shape = np.exp(-((hours - 5) ** 2) / 14.0)
    hype_curve = np.clip(hype * (0.55 + 0.45 * peak_shape) * (0.6 + 0.5 * virality_norm), 0, 1)

    # Trust temporarily dips during peak excitement; bullish regimes recover trust faster.
    trust_dip = 0.18 * np.exp(-((hours - 6) ** 2) / 12.0)
    recovery = 0.18 * (hours / 23.0) if regime == "bullish" else 0.06 * (hours / 23.0)
    trust_curve = np.clip(trust - trust_dip + recovery, 0, 1)

    # Fear remains muted early, then reacts to adverse regime dynamics.
    fear_curve = np.full(24, fear * 0.75)
    fear_curve[7:] = np.clip(fear_curve[7:] + np.linspace(0.05, 0.2, 17), 0, 1)
    if regime == "pump_dump":
        fear_curve[7:] = np.maximum(fear_curve[7:], np.linspace(0.55, 0.85, 17))
    elif regime == "bearish":
        fear_curve[7:] = np.maximum(fear_curve[7:], np.linspace(0.45, 0.72, 17))

    return hype_curve.round(3).tolist(), trust_curve.round(3).tolist(), fear_curve.round(3).tolist()



def _regime_label(regime: str) -> str:
    """Map internal regime key to human-friendly label."""
    return {
        "pump_dump": "Pump & Dump",
        "bullish": "Bullish",
        "bearish": "Bearish",
        "flat": "Flat",
    }.get(regime, "Flat")



def run_simulation(scores: dict[str, Any], whatif: dict[str, Any] = {}) -> dict[str, Any]:
    """Run full 24-hour simulation and return chart-ready outputs."""
    hype = _clamp01(float(scores.get("hype_score", 0.5)) + float(whatif.get("community_bonus", 0)))
    viral = _clamp01(float(scores.get("viral_potential", 0.3)) * float(whatif.get("influencer_boost", 1.0)))
    trust = _clamp01(float(scores.get("trust_score", 0.5)))
    fear = _clamp01(float(scores.get("fear_score", 0.2)))
    manip = _clamp01(float(scores.get("manipulation_confidence", 0.1)))

    if hype > 0.75 and trust < 0.35:
        regime = "pump_dump"
    elif hype > 0.6 and trust > 0.55:
        regime = "bullish"
    elif fear > 0.65:
        regime = "bearish"
    else:
        regime = "flat"

    virality_curve, peak_mentions = _virality_curve(hype, viral)
    price_curve = _price_curve_from_regime(regime)

    # Confidence band: rerun proxy with hype perturbation to visualize uncertainty.
    band_shift = 0.15 * (1.0 if regime in {"pump_dump", "bullish"} else -1.0)
    price_upper = _smooth(price_curve + abs(band_shift * 22), 3)
    price_lower = _smooth(price_curve - abs(band_shift * 22), 3)

    hype_curve, trust_curve, fear_curve = _sentiment_curves(hype, trust, fear, virality_curve, regime)

    risk = 0.0
    if scores.get("intent") == "pump":
        risk += 0.45
    if hype > 0.75 and trust < 0.35:
        risk += 0.30
    if scores.get("meme_type") == "scam":
        risk += 0.40
    if scores.get("urgency_level") == "fomo":
        risk += 0.20
    if manip > 0.6:
        risk += 0.25
    risk = min(risk, 1.0)

    if risk > 0.7:
        verdict = "HIGH — likely pump & dump"
    elif risk > 0.4:
        verdict = "MODERATE — watch carefully"
    else:
        verdict = "LOW — organic signal"

    exit_hour = int(np.argmax(price_curve)) if regime == "pump_dump" else int(np.argmax(price_curve))

    return {
        "virality_curve": virality_curve,
        "price_curve": price_curve.round(2).tolist(),
        "price_upper": price_upper.round(2).tolist(),
        "price_lower": price_lower.round(2).tolist(),
        "hype_curve": hype_curve,
        "trust_curve": trust_curve,
        "fear_curve": fear_curve,
        "peak_mentions": int(peak_mentions),
        "peak_price_change": float(np.max(price_curve)),
        "exit_hour": exit_hour,
        "manipulation_risk": float(round(risk, 3)),
        "manipulation_verdict": verdict,
        "price_regime": regime,
        "regime_label": _regime_label(regime),
    }
