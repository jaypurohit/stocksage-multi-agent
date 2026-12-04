# test_db.py  — run from the project root
from dotenv import load_dotenv
load_dotenv()

import os
from sqlalchemy import create_engine, text

url = os.getenv("DATABASE_URL")
if url and url.startswith("postgresql://"):
    url = url.replace("postgresql://", "postgresql+psycopg://", 1)  # use psycopg 3

engine = create_engine(url)
with engine.connect() as conn:
    print("Connected:", conn.execute(text("SELECT version()")).scalar())