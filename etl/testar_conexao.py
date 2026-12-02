import os
from dotenv import load_dotenv
from sqlalchemy import create_engine, text

load_dotenv()

url = os.getenv("DATABASE_URL")
if not url:
    raise ValueError("DATABASE_URL não encontrada no arquivo .env")

url = url.replace("postgres://", "postgresql+psycopg2://", 1)
engine = create_engine(url)

with engine.connect() as conn:
    versao = conn.execute(text("SELECT version();")).scalar()
    print("Conexão OK! ->", versao)