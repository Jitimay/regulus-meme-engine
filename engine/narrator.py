"""LLM narrative generator for meme simulation outputs."""

from __future__ import annotations

import json
import os
from typing import Any

from dotenv import load_dotenv
from groq import Groq

from engine.ai_layer import strip_json

load_dotenv()

MODEL_NAME = "llama-3.1-70b-versatile"



def _fallback_narrative() -> dict[str, str]:
    """Return safe narrative when LLM output cannot be parsed."""
    return {
        "headline": "Volatility signal detected; manage exposure tightly.",
        "analysis": "This meme shows mixed conviction with speculative momentum. The next 6 to 24 hours may produce sharp swings as liquidity chases attention. The key risk is a fast reversal after peak hype.",
        "exit_advice": "Scale out into strength and avoid oversized entries.",
        "confidence": "low",
    }



def generate_narrative(scores: dict[str, Any], simulation: dict[str, Any], whatif: dict[str, Any] = {}) -> dict[str, str]:
    """Generate headline, analysis, exit advice, and confidence via Groq."""
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        return _fallback_narrative()

    summary = (
        f"Meme type: {scores.get('meme_type')}, Intent: {scores.get('intent')}\n"
        f"Hype: {scores.get('hype_score', 0.0):.2f}, Trust: {scores.get('trust_score', 0.0):.2f}, Fear: {scores.get('fear_score', 0.0):.2f}\n"
        f"Regime: {simulation.get('price_regime')}, Peak price change: {simulation.get('peak_price_change', 0.0):+.1f}%\n"
        f"Manipulation risk: {simulation.get('manipulation_risk', 0.0):.2f} — {simulation.get('manipulation_verdict')}\n"
        f"Exit hour: {simulation.get('exit_hour')}\n"
        f"What-if: {json.dumps(whatif)}"
    )

    try:
        client = Groq(api_key=api_key)
        response = client.chat.completions.create(
            model=MODEL_NAME,
            temperature=0.3,
            messages=[
                {"role": "system", "content": "You are a crypto analyst. Return ONLY valid JSON."},
                {
                    "role": "user",
                    "content": (
                        "Use this summary and return JSON with exactly keys headline, analysis, exit_advice, confidence. "
                        "headline: max 12 words, punchy verdict like a Bloomberg terminal alert. "
                        "analysis: exactly 3 sentences: (1) what this meme signals, (2) what happens in 6-24h, (3) key risk or opportunity. "
                        "exit_advice: one action sentence for a trader. "
                        "confidence: low|medium|high. "
                        f"Summary:\n{summary}"
                    ),
                },
            ],
        )
        raw = response.choices[0].message.content or ""
        parsed = json.loads(strip_json(raw))
    except Exception:
        return _fallback_narrative()

    fallback = _fallback_narrative()
    return {
        "headline": str(parsed.get("headline", fallback["headline"])),
        "analysis": str(parsed.get("analysis", fallback["analysis"])),
        "exit_advice": str(parsed.get("exit_advice", fallback["exit_advice"])),
        "confidence": str(parsed.get("confidence", fallback["confidence"])).lower(),
    }
