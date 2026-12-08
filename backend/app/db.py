from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker


def normalize_database_url(url: str) -> str:
    """Use the psycopg 3 driver for plain postgresql:// URLs."""
    if url.startswith("postgresql://"):
        return "postgresql+psycopg://" + url[len("postgresql://") :]
    return url


def create_session_factory(database_url: str) -> sessionmaker[Session]:
    engine = create_engine(normalize_database_url(database_url), pool_pre_ping=True)
    return sessionmaker(engine, expire_on_commit=False)
