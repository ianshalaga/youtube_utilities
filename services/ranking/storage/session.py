from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker


db_engine_name = "sqlite"
db_path = Path(__file__).resolve().parents[3] / "sse.db"

DATABASE_URL = f"{db_engine_name}:///{db_path.as_posix()}"

engine = create_engine(
    DATABASE_URL,
    echo=False,
    future=True
)

SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
    future=True,
)
