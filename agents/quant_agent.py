import os
import duckdb
from dotenv import load_dotenv
from langchain_anthropic import ChatAnthropic
from config import GOLD_PATH

load_dotenv()
import os
from sqlalchemy import create_engine, text

def _make_engine():
    url = os.getenv("DATABASE_URL")
    if url.startswith("postgresql://"):
        url = url.replace("postgresql://", "postgresql+psycopg://", 1)
    return create_engine(url, pool_pre_ping=True)   # pre_ping handles Neon scale-to-zero


class QuantAgent:
    """
    A COMPUTE specialist — not RAG. Where the news agent RETRIEVES text, this
    one COMPUTES from the gold analytics layer: it pulls the real numbers for a
    ticker and phrases them in answer to the question. This is a different agent
    TYPE (tool/data use), which is what makes the system genuinely collaborative.
    """
    name = "quant"
    description = "Quantitative stock metrics — price, returns, moving averages, volatility, trend"

    def __init__(self):
        self.gold_file = os.path.join(GOLD_PATH, "prices_daily.parquet")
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
            return conn.execute(query, {"ticker": ticker}).mappings().first()

    def _fetch_metrics(self, ticker):
        """Query the gold layer for the latest computed metrics for this ticker."""
        con = duckdb.connect()
        row = con.execute(
            "SELECT date, close, daily_return, ma_7, ma_30, volatility_30, cumulative_return "
            f"FROM read_parquet('{self.gold_file}') "
            "WHERE ticker = ? ORDER BY date DESC LIMIT 1",
            [ticker.upper()],
        ).fetchdf()
        con.close()
        return row.iloc[0].to_dict() if not row.empty else None

    def answer(self, query, ticker=None):
        if not ticker:
            return {"specialist": self.name,
                    "answer": "No ticker provided for quantitative analysis.", "metrics": None}

        m = self._fetch_metrics(ticker)
        if m is None:
            return {"specialist": self.name,
                    "answer": f"No analytics found for {ticker.upper()}.", "metrics": None}

        # ground the LLM in the REAL computed numbers (not retrieved text)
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
        resp = self.llm.invoke([("human", prompt)]).content
        return {"specialist": self.name, "answer": resp, "metrics": m}
if __name__ == "__main__":
    qa = QuantAgent()
    r = qa.answer("How volatile has NVDA been and what's the trend?", ticker="NVDA")
    print(r["answer"])