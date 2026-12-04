# migrate_gold_to_postgres.py — run from the project root
from dotenv import load_dotenv
load_dotenv()

import os
import duckdb
from sqlalchemy import create_engine, text
import config  # for GOLD_PATH

# 1. Read gold from Parquet via DuckDB
#    (match the same path/pattern your quant_agent uses to read gold)
gold_src = os.path.join(config.GOLD_PATH, "*.parquet") if os.path.isdir(config.GOLD_PATH) else config.GOLD_PATH
df = duckdb.sql(f"SELECT * FROM read_parquet('{gold_src}')").df()
print(f"Read {len(df)} rows | columns: {list(df.columns)}")

# 2. Connect to Neon (psycopg 3 dialect)
url = os.getenv("DATABASE_URL")
if url.startswith("postgresql://"):
    url = url.replace("postgresql://", "postgresql+psycopg://", 1)
engine = create_engine(url)

# 3. Load into Postgres (replace table each run — safe to re-run)
df.to_sql("gold_prices", engine, if_exists="replace", index=False, chunksize=1000)
print(f"Loaded {len(df)} rows into gold_prices")

# 4. Index for the (ticker, latest-date) query pattern
with engine.begin() as conn:
    conn.execute(text(
        'CREATE INDEX IF NOT EXISTS idx_gold_ticker_date ON gold_prices (ticker, "date" DESC)'
    ))
print("Index idx_gold_ticker_date ready")

# 5. Sanity check
with engine.connect() as conn:
    n = conn.execute(text("SELECT COUNT(*) FROM gold_prices")).scalar()
    row = conn.execute(text(
        'SELECT * FROM gold_prices WHERE ticker = \'NVDA\' ORDER BY "date" DESC LIMIT 1'
    )).fetchone()
print(f"Postgres row count: {n}")
print("NVDA latest row:", row)