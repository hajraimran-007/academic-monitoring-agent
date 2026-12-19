import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL

# Load the .env file from the server folder
load_dotenv(Path(__file__).resolve().parent.parent / ".env")

# URL.create handles special characters in the password safely
DATABASE_URL = URL.create(
    drivername="postgresql+psycopg",
    username=os.getenv("DB_USER"),
    password=os.getenv("DB_PASSWORD"),
    host=os.getenv("DB_HOST"),
    port=int(os.getenv("DB_PORT", "5432")),
    database=os.getenv("DB_NAME"),
)

engine = create_engine(DATABASE_URL)


def test_connection():
    with engine.connect() as conn:
        db = conn.execute(text("SELECT current_database()")).scalar()
        tables = conn.execute(
            text("SELECT count(*) FROM information_schema.tables "
                 "WHERE table_schema = 'public'")
        ).scalar()
        print(f"Connected to: {db}")
        print(f"Tables found: {tables}")


if __name__ == "__main__":
    test_connection()