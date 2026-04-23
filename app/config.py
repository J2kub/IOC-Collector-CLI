import os
from dotenv import load_dotenv

load_dotenv()


def get_database_url() -> str:
    host = os.getenv("DB_HOST")
    port = os.getenv("DB_PORT")
    db_name = os.getenv("DB_NAME")
    user = os.getenv("DB_USER")
    password = os.getenv("DB_PASSWORD")

    print("DB_HOST =", host)
    print("DB_PORT =", port)
    print("DB_NAME =", db_name)
    print("DB_USER =", user)
    print("DB_PASSWORD =", password)

    return f"postgresql+psycopg2://{user}:{password}@{host}:{port}/{db_name}"