"""Live token feed integration via DexScreener with resilient fallbacks."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

import requests

from engine.ai_layer import analyze_meme
from engine.simulation import run_simulation

DEX_TOKEN_URL = "https://api.dexscreener.com/latest/dex/tokens/BNB"
DEX_SEARCH_URL = "https://api.dexscreener.com/latest/dex/search?q=fourMeme"



def _mock_tokens() -> list[dict[str, Any]]:
    """Provide realistic fallback tokens when live feed is unavailable."""
    now = datetime.now(timezone.utc)
    return [
        {
            "name": "MoonPepe",
            "symbol": "MPEPE",
            "price_usd": 0.00042,
            "price_change_24h": 38.7,
            "volume_24h": 124500,
            "liquidity": 45200,
            "pair_created_at": (now - timedelta(hours=3)).isoformat(),
            "url": "https://dexscreener.com/bsc/mock-mpepe",
            "meme_text": "MPEPE just launched on Four.meme — new token, get in early 🚀",
        },
        {
            "name": "CZDog",
            "symbol": "CZDOG",
            "price_usd": 0.0021,
            "price_change_24h": -12.4,
            "volume_24h": 89200,
            "liquidity": 38400,
            "pair_created_at": (now - timedelta(hours=8)).isoformat(),
            "url": "https://dexscreener.com/bsc/mock-czdog",
            "meme_text": "CZDOG just launched on Four.meme — new token, get in early 🚀",
        },
        {
            "name": "RocketBun",
            "symbol": "RBUN",
            "price_usd": 0.00009,
            "price_change_24h": 67.1,
            "volume_24h": 210340,
            "liquidity": 77700,
            "pair_created_at": (now - timedelta(hours=5)).isoformat(),
            "url": "https://dexscreener.com/bsc/mock-rbun",
            "meme_text": "RBUN just launched on Four.meme — new token, get in early 🚀",
        },
        {
            "name": "FomoCat",
            "symbol": "FCAT",
            "price_usd": 0.0012,
            "price_change_24h": 14.8,
            "volume_24h": 65400,
            "liquidity": 26800,
            "pair_created_at": (now - timedelta(hours=14)).isoformat(),
            "url": "https://dexscreener.com/bsc/mock-fcat",
            "meme_text": "FCAT just launched on Four.meme — new token, get in early 🚀",
        },
        {
            "name": "WhalePing",
            "symbol": "WPING",
            "price_usd": 0.0045,
            "price_change_24h": -5.2,
            "volume_24h": 49320,
            "liquidity": 90210,
            "pair_created_at": (now - timedelta(hours=18)).isoformat(),
            "url": "https://dexscreener.com/bsc/mock-wping",
            "meme_text": "WPING just launched on Four.meme — new token, get in early 🚀",
        },
        {
            "name": "Degensignal",
            "symbol": "DGN",
            "price_usd": 0.00033,
            "price_change_24h": 22.9,
            "volume_24h": 112300,
            "liquidity": 55300,
            "pair_created_at": (now - timedelta(hours=22)).isoformat(),
            "url": "https://dexscreener.com/bsc/mock-dgn",
            "meme_text": "DGN just launched on Four.meme — new token, get in early 🚀",
        },
    ]



def _fetch_pairs() -> list[dict[str, Any]]:
    """Fetch pair list from DexScreener endpoints with graceful fallback."""
    for url in (DEX_SEARCH_URL, DEX_TOKEN_URL):
        try:
            response = requests.get(url, timeout=10)
            response.raise_for_status()
            payload = response.json()
            pairs = payload.get("pairs", [])
            if pairs:
                return pairs
        except Exception:
            continue
    return []



def get_live_tokens(limit: int = 8) -> list[dict[str, Any]]:
    """Return recent BNB-chain token list, or fallback mocks if unavailable."""
    pairs = _fetch_pairs()
    if not pairs:
        return _mock_tokens()[:limit]

    cutoff = datetime.now(timezone.utc) - timedelta(hours=24)
    picked: list[dict[str, Any]] = []

    for pair in pairs:
        chain_id = str(pair.get("chainId", "")).lower()
        if chain_id not in {"bsc", "bnb"}:
            continue

        created_ms = pair.get("pairCreatedAt")
        if not created_ms:
            continue

        created_at = datetime.fromtimestamp(int(created_ms) / 1000, tz=timezone.utc)
        if created_at < cutoff:
            continue

        base = pair.get("baseToken", {})
        symbol = str(base.get("symbol", "UNK"))
        name = str(base.get("name", symbol))

        token = {
            "name": name,
            "symbol": symbol,
            "price_usd": float(pair.get("priceUsd") or 0.0),
            "price_change_24h": float((pair.get("priceChange") or {}).get("h24") or 0.0),
            "volume_24h": float((pair.get("volume") or {}).get("h24") or 0.0),
            "liquidity": float((pair.get("liquidity") or {}).get("usd") or 0.0),
            "pair_created_at": created_at.isoformat(),
            "url": str(pair.get("url") or ""),
            "meme_text": f"{symbol} just launched on Four.meme — new token, get in early 🚀",
        }
        picked.append(token)
        if len(picked) >= limit:
            break

    return picked if picked else _mock_tokens()[:limit]



def analyze_live_token(token: dict[str, Any]) -> dict[str, Any]:
    """Run AI analysis and simulation for a token card from live feed."""
    meme_text = token.get("meme_text", "")
    symbol = token.get("symbol", "")
    scores = analyze_meme(meme_text, symbol)
    simulation = run_simulation(scores, {})
    return {
        "token": token,
        "scores": scores,
        "simulation": simulation,
        "summary": {
            "regime": simulation.get("price_regime"),
            "risk": simulation.get("manipulation_risk"),
            "verdict": simulation.get("manipulation_verdict"),
        },
    }
