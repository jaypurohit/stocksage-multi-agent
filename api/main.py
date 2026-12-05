# api/main.py
from dotenv import load_dotenv
load_dotenv()

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from sqlalchemy import text

import config
from shared.db import get_engine
from supervisor.supervisor_graph import Supervisor

from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="StockSage API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],   # Vite dev server
    allow_methods=["*"],
    allow_headers=["*"],
)

supervisor = Supervisor()
engine = get_engine()


class AskRequest(BaseModel):
    question: str
    ticker: str | None = None


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/ask")
def ask(req: AskRequest):
    final_answer, answers = supervisor.answer(req.question, ticker=req.ticker)
    sources = []
    for a in answers:
        sources.extend(a.get("sources", []))
    return {
        "answer": final_answer,
        "routed_to": [a["specialist"] for a in answers],   # ["financial","quant"] or ["medical"]
        "sources": sources,
    }


@app.get("/analytics/{ticker}")
def analytics(ticker: str):
    ticker = ticker.upper()
    if ticker not in config.ALLOWED_SYMBOLS:
        raise HTTPException(status_code=404, detail=f"Unknown ticker: {ticker}")
    query = text("""
        SELECT date, close, daily_return, ma_7, ma_30, cumulative_return, volatility_30
        FROM gold_prices
        WHERE ticker = :ticker
        ORDER BY date DESC
        LIMIT 100
    """)
    with engine.connect() as conn:
        rows = conn.execute(query, {"ticker": ticker}).mappings().all()
    if not rows:
        raise HTTPException(status_code=404, detail=f"No data for {ticker}")
    return {"ticker": ticker, "rows": [dict(r) for r in rows]}