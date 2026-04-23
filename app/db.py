from sqlalchemy import create_engine
from sqlalchemy.orm import Session, declarative_base, sessionmaker
from contextlib import contextmanager
from app.config import get_database_url

DATABASE_URL = get_database_url()

engine = create_engine(DATABASE_URL, echo=True)
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)
Base = declarative_base()

@contextmanager
def get_session() -> Session:
    session = SessionLocal()
    try:
        yield session
        session.commit()
    except Exception as e:
        session.rollback()
        raise e
    finally:
        session.close()