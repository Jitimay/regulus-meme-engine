"""Groq-powered AI signal extraction for meme market analysis."""

from __future__ import annotations

import json
import os
from typing import Any

from dotenv import load_dotenv
from groq import Groq

load_dotenv()

MODEL_NAME = "llama-3.1-70b-versatile"
SYSTEM_PROMPT = (
    "You are a crypto market intelligence AI. Analyze the meme, tweet, or narrative provided.\n"
    "Return ONLY valid JSON. No markdown, no backticks, no explanation, no preamble."
)



def strip_json(raw: str) -> str:
    """Strip markdown fences and slice from first { to last }."""
    cleaned = raw.strip().replace("```json", "").replace("```", "").strip()
    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start == -1 or end == -1 or end <= start:
        return cleaned
    return cleaned[start : end + 1]



def _fallback() -> dict[str, Any]:
    """Return safe default scores when model parsing fails."""
    return {
        "error": True,
        "hype_score": 0.5,
        "trust_score": 0.5,
        "fear_score": 0.2,
        "viral_potential": 0.3,
        "manipulation_confidence": 0.1,
        "meme_type": "neutral",
        "intent": "unclear",
        "keywords": [],
        "target_audience": "general",
        "urgency_level": "low",
        "reasoning": "parse error",
    }



def _clamp01(value: Any, default: float = 0.0) -> float:
    """Convert value to float and clamp within inclusive [0, 1]."""
    try:
        parsed = float(value)
    except (TypeError, ValueError):
        parsed = default
    return max(0.0, min(1.0, parsed))



def analyze_meme(text: str, token_name: str = "") -> dict[str, Any]:
    """Analyze meme text with Groq and return normalized signal JSON."""
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key or not text.strip():
        return _fallback()

    user_prompt = f"""
Analyze this meme/tweet for crypto market signals:

Text: {text}
Token: {token_name if token_name else "unknown"}

Return JSON:
{{
  "meme_type": "hype|fud|sarcasm|neutral|scam",
  "intent": "pump|dump|organic|manipulative|unclear",
  "hype_score": float 0-1,
  "trust_score": float 0-1,
  "fear_score": float 0-1,
  "viral_potential": float 0-1,
  "manipulation_confidence": float 0-1,
  "keywords": [3 strings],
  "target_audience": "retail|whales|developers|general",
  "urgency_level": "low|medium|high|fomo",
  "reasoning": "one sentence"
}}
""".strip()

    try:
        client = Groq(api_key=api_key)
        response = client.chat.completions.create(
            model=MODEL_NAME,
            temperature=0.2,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
        )
        raw = response.choices[0].message.content or ""
        parsed = json.loads(strip_json(raw))
    except Exception:
        return _fallback()

    return {
        "error": False,
        "meme_type": str(parsed.get("meme_type", "neutral")).lower(),
        "intent": str(parsed.get("intent", "unclear")).lower(),
        "hype_score": _clamp01(parsed.get("hype_score"), 0.5),
        "trust_score": _clamp01(parsed.get("trust_score"), 0.5),
        "fear_score": _clamp01(parsed.get("fear_score"), 0.2),
        "viral_potential": _clamp01(parsed.get("viral_potential"), 0.3),
        "manipulation_confidence": _clamp01(parsed.get("manipulation_confidence"), 0.1),
        "keywords": [str(k) for k in parsed.get("keywords", [])][:3],
        "target_audience": str(parsed.get("target_audience", "general")).lower(),
        "urgency_level": str(parsed.get("urgency_level", "low")).lower(),
        "reasoning": str(parsed.get("reasoning", "parse error")),
    }
