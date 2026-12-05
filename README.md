# StockSage Multi-Agent Research System

A **collaborative multi-agent** research assistant. A supervisor routes a question to the right specialist — and for a financial question about a ticker it **fans out** to two specialists at once: a **news RAG agent** and a **quantitative compute agent**, then a synthesizer merges their outputs into one grounded, cited answer. Each RAG specialist is also exposed as its own **MCP server**. The quantitative data is served from **cloud-managed Postgres (Neon)**, fed by a full **medallion data pipeline**.

Built to span four things in one project: **data engineering**, **retrieval-augmented generation (RAG)**, **multi-agent orchestration**, and a **production-style API + cloud database**.

---

## What it does

Ask a question. A **supervisor** decides who should answer, the specialist(s) produce **grounded, cited** output, and a **synthesizer** returns one unified answer.

- *"What are common treatments for type 2 diabetes?"* → **medical** specialist (PubMed corpus) → cited answer with PMIDs.
- *"What's the full picture on NVDA — news and the numbers?"* → **fan-out** to the **financial** specialist (market-news RAG) **and** the **quant** specialist (computed metrics from the gold layer) → synthesized answer combining catalysts *and* the real numbers.

The key idea: the supervisor doesn't just pick one agent — it dispatches a **retrieval** agent and a **compute** agent in parallel and reconciles them, flagging where the sources disagree.

---

## Architecture

```mermaid
flowchart TD
    Q[User query] --> API[FastAPI<br/>POST /ask · GET /analytics · GET /health]
    API --> S[Supervisor<br/>LangGraph: route → dispatch → synthesize]
    S -->|LLM routing| R{Domain?}
    R -->|medical| M[Medical Agent<br/>PubMed RAG]
    R -->|financial + ticker| FO[FAN-OUT]
    FO --> F[Financial Agent<br/>news RAG + ticker filter]
    FO --> QN[Quant Agent<br/>COMPUTE from gold metrics]
    M --> CORE[Shared RAG Core<br/>retrieve → ground → generate]
    F --> CORE
    CORE --> SYN[Synthesizer<br/>merge news + numbers]
    QN --> SYN
    SYN --> A[Grounded, cited answer]

    subgraph VS[ChromaDB · two collections]
        PM[(pubmed_abstracts)]
        FN[(financial_news)]
    end
    M -.-> PM
    F -.-> FN

    subgraph MCP[RAG specialists also exposed as MCP servers]
        MS[medical_server.py]
        FS[financial_server.py]
    end

    subgraph PIPE[Data foundation · medallion pipeline]
        B[Bronze<br/>raw OHLCV] --> SV[Silver<br/>cleaned + validated] --> G[Gold<br/>returns, MAs, volatility]
    end
    G -->|migrate| PG[(Neon Postgres<br/>gold_prices)]
    PG -.serves.-> QN
    PG -.serves.-> API
```

The medical and financial specialists are each independently consumable as **MCP servers**, so any MCP client (Claude Desktop, another agent, an IDE) can use them — the supervisor is just one consumer.

---

## The tracks

### 1. Data Engineering — medallion pipeline + cloud serving
A classic **bronze → silver → gold** pipeline over daily stock prices, served from cloud Postgres:
- **Bronze** — raw OHLCV from the yfinance API, immutable Parquet.
- **Silver** — cleaned and conformed: flattened columns, typed, deduplicated, passed through a **validation gate** (null checks, OHLC sanity, range checks) that **logs rejects rather than dropping silently**.
- **Gold** — analytics in **DuckDB with SQL window functions**: daily returns, 7/30-day moving averages, 30-day rolling volatility, cumulative return.
- **Serving** — gold migrated to **Neon (serverless, cloud-managed Postgres)**: `gold_prices` table, indexed on `(ticker, date DESC)` for the access pattern, idempotent re-loads.

### 2. RAG + Multi-Agent — collaborative orchestration
- **Two RAG corpora** in one ChromaDB (separate collections): PubMed abstracts and financial news.
- **A shared RAG core** — both RAG specialists run identical retrieve → ground → generate logic, differing only by collection and domain prompt.
- **A quantitative compute agent** — *not* RAG; it queries the gold metrics from Postgres and has the LLM phrase the real numbers factually.
- **A LangGraph supervisor** — routes, **fans out** (financial + ticker → news + quant), dispatches, and **synthesizes** multiple answers into one, preserving citations.
- **Metadata-filtered retrieval** — the financial specialist scopes retrieval to a single ticker.
- **MCP servers** — each RAG specialist exposed as a typed tool for any MCP client.

### 3. API — FastAPI service layer
- `POST /ask` — question (+ optional ticker) → routed, synthesized, cited answer.
- `GET /analytics/{ticker}` — gold metrics from Postgres (parameterized, allowed-symbols guardrail).
- `GET /health` — liveness.
- Shared DB engine (`shared/db.py`) with `pool_pre_ping` for Neon's serverless cold-start.

---

## Tech stack

| Layer | Technologies |
|---|---|
| API | FastAPI, Uvicorn, Pydantic |
| Orchestration | LangGraph, LangChain |
| LLM | Claude (Anthropic) |
| Embeddings / Vector store | OpenAI `text-embedding-3-small`, ChromaDB (cosine / HNSW) |
| Data engineering | DuckDB, Parquet, pandas |
| Database | Neon (cloud-managed Postgres), SQLAlchemy, psycopg 3 |
| Data sources | yfinance (prices), Finnhub (news), PubMed (abstracts) |
| Tooling / protocol | MCP (Model Context Protocol) servers |

---

## Project structure

```
stocksage-multi-agent/
├── api/
│   └── main.py                 # FastAPI: /ask, /analytics/{ticker}, /health
├── ingestion/
│   ├── fetch_prices.py         # prices → bronze (yfinance)
│   └── fetch_news.py           # news → bronze (Finnhub)
├── pipeline/
│   ├── prices_silver.py        # bronze → silver (clean + validate)
│   └── prices_gold.py          # silver → gold (window-function analytics, DuckDB)
├── migrate_gold_to_postgres.py # gold Parquet → Neon Postgres (gold_prices)
├── rag/
│   ├── rag_core.py             # shared retrieve → ground → generate
│   ├── build_news_index.py     # financial news → ChromaDB
│   └── build_medical_index.py  # PubMed abstracts → ChromaDB
├── agents/
│   ├── financial_agent.py      # financial specialist (news RAG + ticker filter)
│   ├── medical_agent.py        # medical specialist (PubMed RAG)
│   └── quant_agent.py          # quantitative compute agent (reads gold from Postgres)
├── supervisor/
│   ├── supervisor_graph.py     # LangGraph: route → dispatch (fan-out) → synthesize
│   └── state.py                # shared graph state
├── mcp_servers/
│   ├── financial_server.py     # financial specialist as an MCP server
│   └── medical_server.py       # medical specialist as an MCP server
├── shared/
│   ├── db.py                   # SQLAlchemy engine factory (Neon, pool_pre_ping)
│   └── llm_utils.py            # extract_text() for extended-thinking responses
├── data/                       # medallion layers (Parquet) + chroma_db (gitignored)
└── config.py                   # tickers, paths, settings
```

---

## How it works (the flow)

1. **Route** — the supervisor reads the query and specialists' descriptions; an LLM classifies the domain (medical vs financial). A financial question *with a ticker* fans out to **both** the news and quant agents.
2. **Dispatch** — each routed specialist runs: RAG agents retrieve → ground → cite; the quant agent queries Postgres for the latest computed metrics and phrases them factually.
3. **Synthesize** — one answer passes through; multiple answers are merged by an LLM into a single coherent response that keeps citations and reconciles news with numbers.

Grounding comes from prompts constraining the model to retrieved sources / computed facts with citations — not from temperature.

---

## Setup

```bash
# 1. install
pip install -r requirements.txt

# 2. configure keys + DB in .env
OPENAI_API_KEY=...        # embeddings
ANTHROPIC_API_KEY=...     # generation
FINNHUB_API_KEY=...       # news ingestion
DATABASE_URL=postgresql://user:pass@host/stocksage?sslmode=require   # Neon

# 3. build the data + indexes
python ingestion/fetch_prices.py
python pipeline/prices_silver.py
python pipeline/prices_gold.py
python migrate_gold_to_postgres.py     # gold → Neon Postgres
python ingestion/fetch_news.py
python rag/build_news_index.py
python rag/build_medical_index.py

# 4a. run the multi-agent supervisor directly
python -m supervisor.supervisor_graph

# 4b. or run the API
uvicorn api.main:app --reload          # docs at http://127.0.0.1:8000/docs

# 5. or run a specialist as an MCP server
mcp dev mcp_servers/financial_server.py
```

---

## Design decisions

- **Medallion separation** — immutable bronze means downstream bugs never corrupt source data; layers are re-derivable without re-fetching.
- **Validation gate with logged rejects** — data-quality failures are logged by reason, not silently dropped.
- **Cloud-managed Postgres** — serverless, scale-to-zero; the serving layer is decoupled from the batch pipeline. Indexed for the access pattern; `pool_pre_ping` handles cold-start.
- **Retrieval + compute agents** — the system routes across a RAG agent *and* a compute agent, a genuinely different agent type, and the synthesizer reconciles them.
- **Shared RAG core** — RAG specialists differ only by corpus and prompt.
- **MCP servers** — specialists are independently consumable typed tools, composable across clients.
- **Security hygiene** — secrets in a gitignored `.env`; parameterized SQL everywhere; allowed-symbols input guardrail; agents grounded to sources with a no-investment-advice guardrail.
- **Project-root path anchoring** — scripts are location-independent.

---

## Roadmap

- React front end — chat view (showing routing + citations) and an analytics dashboard over `/analytics`
- JWT auth, rate limiting on the API
- Dockerize + deploy to cloud (Cloud Run, scale-to-zero)
- Evaluation — routing accuracy + Ragas (faithfulness, relevancy, context precision)
- Incremental / scheduled pipeline refresh

---

*A self-directed project exploring production-style data engineering, RAG, agentic orchestration, and cloud-backed APIs.*
