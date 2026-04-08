"""Generate shareable PNG risk cards using Pillow."""

from __future__ import annotations

from datetime import datetime
from io import BytesIO
from typing import Any

from PIL import Image, ImageDraw, ImageFont



def _progress_bar(label: str, value: float, width: int = 10) -> str:
    """Return ASCII-style filled bar with percentage text."""
    clamped = max(0.0, min(1.0, value))
    filled = int(round(clamped * width))
    return f"{label}: {'#' * filled}{'-' * (width - filled)} {int(clamped * 100)}%"



def _curve_color(regime: str) -> tuple[int, int, int]:
    """Map simulation regime to card line color."""
    return {
        "bullish": (68, 255, 136),
        "pump_dump": (255, 68, 68),
        "bearish": (255, 68, 68),
        "flat": (170, 170, 170),
    }.get(regime, (170, 170, 170))



def generate_risk_card(meme_text: str, scores: dict[str, Any], simulation: dict[str, Any], narrative: dict[str, Any]) -> bytes:
    """Build and return a 1200x630 PNG risk card as bytes."""
    img = Image.new("RGB", (1200, 630), "#0a0a0a")
    draw = ImageDraw.Draw(img)
    font = ImageFont.load_default()

    verdict = simulation.get("manipulation_verdict", "LOW - organic signal")
    verdict_safe = verdict.encode("ascii", "ignore").decode("ascii") or "LOW - organic signal"
    risk = float(simulation.get("manipulation_risk", 0.0))
    if risk > 0.7:
        accent = (255, 68, 68)
    elif risk > 0.4:
        accent = (255, 170, 0)
    else:
        accent = (68, 255, 136)

    draw.rectangle((0, 0, 1200, 4), fill=accent)

    draw.text((32, 20), "REGULUS MEME ENGINE", fill=(170, 170, 170), font=font)
    draw.text((950, 20), datetime.now().strftime("%Y-%m-%d %H:%M"), fill=(170, 170, 170), font=font)

    draw.text((40, 120), verdict_safe, fill=accent, font=font)

    # Draw mini price curve using projected 24h points.
    curve = simulation.get("price_curve", [0] * 24)
    if curve:
        min_v = min(curve)
        max_v = max(curve)
        span = max(max_v - min_v, 1)
        pts = []
        for i, v in enumerate(curve):
            x = 420 + int(i * (700 / 23))
            y = 320 - int(((v - min_v) / span) * 180)
            pts.append((x, y))
        draw.line(pts, fill=_curve_color(simulation.get("price_regime", "flat")), width=3)

    draw.text((40, 430), _progress_bar("Hype", float(scores.get("hype_score", 0))), fill=(210, 210, 210), font=font)
    draw.text((40, 460), _progress_bar("Trust", float(scores.get("trust_score", 0))), fill=(210, 210, 210), font=font)
    draw.text((40, 490), _progress_bar("Fear", float(scores.get("fear_score", 0))), fill=(210, 210, 210), font=font)

    draw.text((930, 500), "@RegulusMeme", fill=(120, 120, 120), font=font)
    draw.text((860, 530), "four.meme AI Sprint 2026", fill=(120, 120, 120), font=font)

    trimmed = (meme_text[:150] + "...") if len(meme_text) > 150 else meme_text
    draw.text((40, 585), f'"{trimmed}"', fill=(140, 140, 140), font=font)

    # Keep narrative headline visible for social sharing context.
    draw.text((40, 540), str(narrative.get("headline", "")), fill=(200, 200, 200), font=font)

    buffer = BytesIO()
    img.save(buffer, format="PNG")
    return buffer.getvalue()
