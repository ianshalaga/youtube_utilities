import os
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker


db_engine_name = "sqlite"
project_root = Path(__file__).resolve().parents[3]
db_path = Path(
    os.environ.get(
        "RANKING_DB_PATH",
        project_root / "data" / "ranking" / "testing" / "ranking_test.db",
    )
).expanduser().resolve()

original_db_path = (project_root / "sse.db").resolve()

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

ORIGINAL_DATABASE_URL = f"{db_engine_name}:///{original_db_path.as_posix()}"
original_engine = create_engine(
    ORIGINAL_DATABASE_URL,
    echo=False,
    future=True,
)

OriginalSessionLocal = sessionmaker(
    bind=original_engine,
    autoflush=False,
    autocommit=False,
    future=True,
)
