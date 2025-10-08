from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
import os
from dotenv import load_dotenv

load_dotenv()

db_url = os.getenv("database_url")
if db_url is None:
    raise ValueError("Database environment variable is not set")

engine = create_engine(db_url)

SessionLocal = sessionmaker(autoflush=False, autocommit=False, bind=engine)

Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db

    except Exception as e:
        print("Database Error ", e)
        raise
    finally:
        db.close()
