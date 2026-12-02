import os
from pathlib import Path
from dotenv import load_dotenv
from sqlalchemy import create_engine, text

load_dotenv()

SQL_PATH = Path("sql/views_analiticas.sql")


def aplicar_sql():
    url = os.getenv("DATABASE_URL")
    if not url:
        raise ValueError("DATABASE_URL não encontrada no arquivo .env")

    url = url.replace("postgres://", "postgresql+psycopg2://", 1)
    engine = create_engine(url)

    script = SQL_PATH.read_text(encoding="utf-8")
    comandos = [cmd.strip() for cmd in script.split(";") if cmd.strip()]

    with engine.begin() as conn:
        for cmd in comandos:
            conn.execute(text(cmd))

        views = conn.execute(
            text(
                """
                SELECT table_name
                FROM information_schema.views
                WHERE table_schema = 'public'
                ORDER BY table_name;
                """
            )
        ).scalars().all()

    print("Modelagem SQL aplicada com sucesso na Aiven!")
    print("Views disponíveis no banco:", views)


if __name__ == "__main__":
    aplicar_sql()