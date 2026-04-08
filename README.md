# Regulus Meme Engine

Regulus Meme Engine is an AI system that simulates how memes move crypto markets.

## Features
- Groq/Llama 3.1 signal extraction (hype, trust, fear, intent, manipulation)
- 24-hour rule-based virality, price, and sentiment simulation
- AI narrative + risk verdict + trader exit advice
- Live token feed from DexScreener (Four.meme-style launch discovery)
- Shareable 1200x630 Risk Card export
- Historical backtest section with real BNB meme-token events

## Setup
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# add GROQ_API_KEY
python -m streamlit run app.py
```

## Quick test memes
- New token just dropped on Four.meme 🚀 100x incoming, devs are based, liquidity locked, CZ is watching 👀
- GM frens. Slow and steady. Team just shipped v2 quietly, no hype, just building. DYOR but this one feels different.
- This project is going to zero. Founders just rugged 3 other projects. Dev wallet holds 40%. Run.
- Just got off a call with the team. Big announcement tomorrow. Loading my bags now. You've been warned. 👀

## Notes
- If live feed API is unavailable, the app auto-uses cached mock tokens.
- This tool is for educational simulation only, not financial advice.
# regulus-meme-engine
