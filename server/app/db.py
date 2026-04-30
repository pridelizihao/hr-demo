import os
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

BASE_DIR = Path(__file__).resolve().parents[1]
DEFAULT_DB_URL = f"sqlite:///{(BASE_DIR / 'dev.db').as_posix()}"
DB_URL = os.getenv("HR_DEMO_DB_URL", DEFAULT_DB_URL)
engine = create_engine(DB_URL, connect_args={"check_same_thread": False})

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
