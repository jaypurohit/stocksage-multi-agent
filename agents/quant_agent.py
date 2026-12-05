import os
from dotenv import load_dotenv
from sqlalchemy import text
from langchain_anthropic import ChatAnthropic

from shared.db import get_engine
from shared.llm_utils import extract_text

load_dotenv()


class QuantAgent:
    """
    A COMPUTE specialist — not RAG. Where the news agent RETRIEVES text, this
    one COMPUTES from the gold analytics layer (now in cloud Postgres): it pulls
    the real numbers for a ticker and phrases them to answer the question.
    """
    name = "quant"
    description = "Quantitative stock metrics — price, returns, moving averages, volatility, trend"

    def __init__(self):
        self.engine = get_engine()
        self.llm = ChatAnthropic(model="claude-sonnet-5-5", max_tokens=1500)

    def _get_metrics(self, ticker: str):
        query = text("""
            SELECT ticker, date, close, prev_close, daily_return,
                   ma_7, ma_30, cumulative_return, volatility_30
            FROM gold_prices
            WHERE ticker = :ticker
            ORDER BY date DESC
            LIMIT 1
        """)
        with self.engine.connect() as conn:
            return conn.execute(query, {"ticker": ticker.upper()}).mappings().first()

    def answer(self, query, ticker=None):
        if not ticker:
            return {"specialist": self.name,
                    "answer": "No ticker provided for quantitative analysis.", "metrics": None}

        m = self._get_metrics(ticker)
        if m is None:
            return {"specialist": self.name,
                    "answer": f"No analytics found for {ticker.upper()}.", "metrics": None}

        facts = (
            f"{ticker.upper()} as of {m['date']}: close={m['close']:.2f}, "
            f"daily_return={m['daily_return']:.4f}, 7-day MA={m['ma_7']:.2f}, "
            f"30-day MA={m['ma_30']:.2f}, 30-day volatility={m['volatility_30']:.4f}, "
            f"cumulative_return={m['cumulative_return']:.4f}"
        )
        prompt = (
            "You are a quantitative stock analyst. Using ONLY these computed metrics, "
            "answer the question factually and concisely — report the numbers, don't give advice.\n\n"
            f"Metrics: {facts}\n\nQuestion: {query}"
        )
        resp = extract_text(self.llm.invoke([("human", prompt)]))
        return {"specialist": self.name, "answer": resp, "metrics": dict(m)}


if __name__ == "__main__":
    qa = QuantAgent()
    r = qa.answer("How volatile has NVDA been and what's the trend?", ticker="NVDA")
    print(r["answer"])