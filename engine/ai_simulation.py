"""LLM-driven simulation that generates full 24-hour curves as JSON."""

from __future__ import annotations

import json
import os
from typing import Any, Callable

import numpy as np
from dotenv import load_dotenv
from groq import Groq

from engine.ai_layer import strip_json
from engine.simulation import run_simulation

load_dotenv()

MODEL_NAME = "llama-3.1-70b-versatile"


def _clamp(x: float, lo: float, hi: float) -> float:
    """Clamp numeric value into [lo, hi]."""
    return float(max(lo, min(hi, x)))


def _validate_curve_list(raw: Any, clamp_fn: Callable[[float], float] | None = None) -> list[float] | None:
    """Validate a 24-point curve array and coerce values to floats."""
    if not isinstance(raw, list) or len(raw) != 24:
        return None
    out: list[float] = []
    try:
        for v in raw:
            f = float(v)
            out.append(clamp_fn(f) if clamp_fn else f)
    except (TypeError, ValueError):
        return None
    return out


def _fallback(scores: dict[str, Any], whatif: dict[str, Any]) -> dict[str, Any]:
    """Fallback to deterministic simulation if LLM output is invalid."""
    return run_simulation(scores, whatif)


def run_ai_simulation(scores: dict[str, Any], whatif: dict[str, Any] = {}) -> dict[str, Any]:
    """Generate curves via LLM and return the same schema as `run_simulation`."""
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        return _fallback(scores, whatif)

    hype = float(scores.get("hype_score", 0.5)) + float(whatif.get("community_bonus", 0.0))
    viral = float(scores.get("viral_potential", 0.3)) * float(whatif.get("influencer_boost", 1.0))
    hype = _clamp(hype, 0.0, 1.0)
    viral = _clamp(viral, 0.0, 1.0)

    system_prompt = "Return ONLY valid JSON. No markdown, no backticks, no preamble."

    user_prompt = (
        "You are simulating a 24-hour crypto meme market reaction timeline.\n"
        "Generate smooth hour-by-hour curves (hours 0-23). Avoid step functions.\n\n"
        "Input scores (0-1 unless noted):\n"
        + json.dumps(
            {
                "meme_type": scores.get("meme_type"),
                "intent": scores.get("intent"),
                "hype_score": scores.get("hype_score"),
                "trust_score": scores.get("trust_score"),
                "fear_score": scores.get("fear_score"),
                "viral_potential": scores.get("viral_potential"),
                "manipulation_confidence": scores.get("manipulation_confidence"),
                "urgency_level": scores.get("urgency_level"),
            }
        )
        + "\n\nWhat-if modifiers:\n"
        + json.dumps(whatif)
        + "\n\nDerived (after modifiers): hype="
        + f"{hype:.3f}, viral={viral:.3f}\n\n"
        "Return JSON with this exact schema:\n"
        "{\n"
        "  \"virality_curve\": [24 floats],\n"
        "  \"price_curve\": [24 floats],\n"
        "  \"price_upper\": [24 floats],\n"
        "  \"price_lower\": [24 floats],\n"
        "  \"hype_curve\": [24 floats],\n"
        "  \"trust_curve\": [24 floats],\n"
        "  \"fear_curve\": [24 floats],\n"
        "  \"peak_mentions\": int,\n"
        "  \"peak_price_change\": float,\n"
        "  \"exit_hour\": int,\n"
        "  \"manipulation_risk\": float,\n"
        "  \"manipulation_verdict\": str,\n"
        "  \"price_regime\": str,\n"
        "  \"regime_label\": str\n"
        "}\n"
    )

    try:
        client = Groq(api_key=api_key)
        response = client.chat.completions.create(
            model=MODEL_NAME,
            temperature=0.35,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        )
        raw = response.choices[0].message.content or ""
        parsed = json.loads(strip_json(raw))
    except Exception:
        return _fallback(scores, whatif)

    # Validate required arrays
    virality_curve = _validate_curve_list(
        parsed.get("virality_curve"), clamp_fn=lambda x: _clamp(x, 0.0, 200000.0)
    )
    price_curve = _validate_curve_list(parsed.get("price_curve"), clamp_fn=lambda x: _clamp(x, -100.0, 200.0))
    price_upper = _validate_curve_list(parsed.get("price_upper"), clamp_fn=lambda x: _clamp(x, -100.0, 200.0))
    price_lower = _validate_curve_list(parsed.get("price_lower"), clamp_fn=lambda x: _clamp(x, -100.0, 200.0))
    hype_curve = _validate_curve_list(parsed.get("hype_curve"), clamp_fn=lambda x: _clamp(x, 0.0, 1.0))
    trust_curve = _validate_curve_list(parsed.get("trust_curve"), clamp_fn=lambda x: _clamp(x, 0.0, 1.0))
    fear_curve = _validate_curve_list(parsed.get("fear_curve"), clamp_fn=lambda x: _clamp(x, 0.0, 1.0))

    required_ok = all(
        v is not None
        for v in (
            virality_curve,
            price_curve,
            price_upper,
            price_lower,
            hype_curve,
            trust_curve,
            fear_curve,
        )
    )
    if not required_ok:
        return _fallback(scores, whatif)

    # Enforce ordering for confidence band.
    upper = np.array(price_upper, dtype=float)
    lower = np.array(price_lower, dtype=float)
    upper_fixed = np.maximum(upper, lower)
    lower_fixed = np.minimum(upper, lower)

    peak_mentions = parsed.get("peak_mentions")
    exit_hour = parsed.get("exit_hour")

    peak_mentions_i = int(float(peak_mentions)) if peak_mentions is not None else int(max(virality_curve))
    peak_mentions_i = max(0, peak_mentions_i)

    exit_hour_i = int(float(exit_hour)) if exit_hour is not None else int(np.argmax(price_curve))
    exit_hour_i = max(0, min(23, exit_hour_i))

    peak_price_change = parsed.get("peak_price_change")
    peak_price_change_f = float(peak_price_change) if peak_price_change is not None else float(np.max(price_curve))

    manipulation_risk = parsed.get("manipulation_risk", 0.0)
    manipulation_risk_f = _clamp(float(manipulation_risk), 0.0, 1.0)

    verdict = str(parsed.get("manipulation_verdict", "LOW — organic signal"))
    price_regime = str(parsed.get("price_regime", "flat"))
    regime_label = str(parsed.get("regime_label", price_regime.title()))

    return {
        "virality_curve": [float(x) for x in virality_curve],
        "price_curve": [float(x) for x in price_curve],
        "price_upper": [float(x) for x in upper_fixed.round(2).tolist()],
        "price_lower": [float(x) for x in lower_fixed.round(2).tolist()],
        "hype_curve": [float(x) for x in hype_curve],
        "trust_curve": [float(x) for x in trust_curve],
        "fear_curve": [float(x) for x in fear_curve],
        "peak_mentions": peak_mentions_i,
        "peak_price_change": peak_price_change_f,
        "exit_hour": exit_hour_i,
        "manipulation_risk": float(round(manipulation_risk_f, 3)),
        "manipulation_verdict": verdict,
        "price_regime": price_regime,
        "regime_label": regime_label,
    }

