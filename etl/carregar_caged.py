import os
import time
import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine, text

load_dotenv()

CAMINHO_ARQUIVO = "dados_brutos/CAGEDMOV202610/CAGEDMOV202610.txt"
CHUNK_SIZE = 200_000

COLUNAS_USO = [
    "competênciamov",
    "região",
    "uf",
    "seção",
    "saldomovimentação",
    "idade",
    "raçacor",
    "sexo",
    "tipomovimentação",
    "salário",
]

MAPA_REGIAO = {
    1: "Norte",
    2: "Nordeste",
    3: "Sudeste",
    4: "Sul",
    5: "Centro-Oeste",
}

MAPA_UF = {
    11: "RO", 12: "AC", 13: "AM", 14: "RR", 15: "PA", 16: "AP", 17: "TO",
    21: "MA", 22: "PI", 23: "CE", 24: "RN", 25: "PB", 26: "PE", 27: "AL",
    28: "SE", 29: "BA", 31: "MG", 32: "ES", 33: "RJ", 35: "SP", 41: "PR",
    42: "SC", 43: "RS", 50: "MS", 51: "MT", 52: "GO", 53: "DF",
}

MAPA_SECAO = {
    "A": "Agricultura, Pecuária e Pesca",
    "B": "Indústrias Extrativas",
    "C": "Indústrias de Transformação",
    "D": "Eletricidade e Gás",
    "E": "Água, Esgoto e Gestão de Resíduos",
    "F": "Construção",
    "G": "Comércio e Reparação de Veículos",
    "H": "Transporte, Armazenagem e Correio",
    "I": "Alojamento e Alimentação",
    "J": "Informação e Comunicação",
    "K": "Atividades Financeiras e Seguros",
    "L": "Atividades Imobiliárias",
    "M": "Atividades Profissionais e Técnicas",
    "N": "Atividades Administrativas",
    "O": "Administração Pública e Defesa",
    "P": "Educação",
    "Q": "Saúde Humana e Serviços Sociais",
    "R": "Artes, Cultura, Esporte e Recreação",
    "S": "Outras Atividades de Serviços",
    "T": "Serviços Domésticos",
    "U": "Organismos Internacionais",
}

MAPA_SEXO = {
    1: "Masculino",
    3: "Feminino",
    9: "Não identificado",
}

MAPA_RACA = {
    1: "Branca",
    2: "Preta",
    3: "Parda",
    4: "Amarela",
    5: "Indígena",
    6: "Não informada",
    9: "Não identificado",
}

MAPA_TIPO_MOV = {
    10: "Admissão - Primeiro Emprego",
    20: "Admissão - Reemprego",
    25: "Admissão - Prazo Determinado",
    31: "Desligamento - Sem Justa Causa",
    32: "Desligamento - Com Justa Causa",
    33: "Desligamento - Culpa Recíproca",
    35: "Admissão - Reintegração",
    40: "Desligamento - A Pedido",
    43: "Desligamento - Término Prazo Determinado",
    45: "Desligamento - Término de Contrato",
    50: "Desligamento - Aposentadoria",
    60: "Desligamento - Morte",
    70: "Admissão - Transferência",
    80: "Desligamento - Transferência",
    90: "Desligamento - Acordo",
    97: "Admissão - Ignorado",
    98: "Desligamento - Ignorado",
    99: "Não identificado",
}


def criar_engine():
    url = os.getenv("DATABASE_URL")
    if not url:
        raise ValueError("DATABASE_URL não encontrada no arquivo .env")
    url = url.replace("postgres://", "postgresql+psycopg2://", 1)
    return create_engine(url)


def executar_etl():
    inicio = time.time()
    print(f"Iniciando leitura em blocos de: {CAMINHO_ARQUIVO}")

    chaves_resumo = [
        "competencia",
        "regiao",
        "uf_sigla",
        "secao_codigo",
        "secao_nome",
        "sexo_desc",
        "raca_cor_desc",
        "faixa_etaria",
    ]
    metricas_resumo = [
        "admissoes",
        "desligamentos",
        "saldo",
        "total_movimentacoes",
        "soma_salario",
        "qtd_salario_valido",
    ]

    chaves_motivos = [
        "competencia",
        "regiao",
        "uf_sigla",
        "secao_nome",
        "sexo_desc",
        "tipo_mov_desc",
    ]
    metricas_motivos = ["admissoes", "desligamentos", "total_movimentacoes"]

    partes_resumo = []
    partes_motivos = []
    total_linhas_lidas = 0

    leitor = pd.read_csv(
        CAMINHO_ARQUIVO,
        sep=";",
        usecols=COLUNAS_USO,
        chunksize=CHUNK_SIZE,
        encoding="utf-8",
        low_memory=False,
    )

    for i, chunk in enumerate(leitor, start=1):
        total_linhas_lidas += len(chunk)

        chunk["competencia"] = chunk["competênciamov"].astype(str).str.strip()
        chunk["regiao"] = (
            pd.to_numeric(chunk["região"], errors="coerce")
            .map(MAPA_REGIAO)
            .fillna("Não identificado")
        )
        chunk["uf_sigla"] = (
            pd.to_numeric(chunk["uf"], errors="coerce")
            .map(MAPA_UF)
            .fillna("NI")
        )
        chunk["secao_codigo"] = chunk["seção"].astype(str).str.strip().str.upper()
        chunk["secao_nome"] = chunk["secao_codigo"].map(MAPA_SECAO).fillna("Outros / Não informado")
        chunk["sexo_desc"] = (
            pd.to_numeric(chunk["sexo"], errors="coerce")
            .map(MAPA_SEXO)
            .fillna("Não identificado")
        )
        chunk["raca_cor_desc"] = (
            pd.to_numeric(chunk["raçacor"], errors="coerce")
            .map(MAPA_RACA)
            .fillna("Não identificado")
        )
        chunk["tipo_mov_desc"] = (
            pd.to_numeric(chunk["tipomovimentação"], errors="coerce")
            .map(MAPA_TIPO_MOV)
            .fillna("Outros / Não identificado")
        )

        idade_num = pd.to_numeric(chunk["idade"], errors="coerce")
        chunk["faixa_etaria"] = (
            pd.cut(
                idade_num,
                bins=[0, 17, 24, 29, 39, 49, 64, 120],
                labels=["Até 17", "18 a 24", "25 a 29", "30 a 39", "40 a 49", "50 a 64", "65+"],
            )
            .astype("object")
            .fillna("Não informado")
        )

        saldo_num = pd.to_numeric(chunk["saldomovimentação"], errors="coerce").fillna(0).astype(int)
        chunk["admissoes"] = (saldo_num == 1).astype(int)
        chunk["desligamentos"] = (saldo_num == -1).astype(int)
        chunk["saldo"] = saldo_num
        chunk["total_movimentacoes"] = 1

        # Converte vírgula decimal e descarta zeros/outliers extremos para média salarial real
        sal_num = pd.to_numeric(
            chunk["salário"].astype(str).str.replace(",", ".", regex=False),
            errors="coerce",
        )
        sal_valido = sal_num.where((sal_num > 0) & (sal_num <= 100_000))
        chunk["soma_salario"] = sal_valido.fillna(0.0)
        chunk["qtd_salario_valido"] = sal_valido.notna().astype(int)

        partes_resumo.append(
            chunk.groupby(chaves_resumo, as_index=False)[metricas_resumo].sum()
        )
        partes_motivos.append(
            chunk.groupby(chaves_motivos, as_index=False)[metricas_motivos].sum()
        )

        print(f"Bloco {i} processado ({total_linhas_lidas:,} linhas lidas até agora)...")

    print("Consolidando agregações finais...")
    df_resumo = (
        pd.concat(partes_resumo, ignore_index=True)
        .groupby(chaves_resumo, as_index=False)[metricas_resumo]
        .sum()
    )
    df_resumo["soma_salario"] = df_resumo["soma_salario"].round(2)

    df_motivos = (
        pd.concat(partes_motivos, ignore_index=True)
        .groupby(chaves_motivos, as_index=False)[metricas_motivos]
        .sum()
    )

    print(
        f"Pronto para carga -> caged_resumo_nacional: {len(df_resumo):,} linhas | "
        f"caged_motivos_movimentacao: {len(df_motivos):,} linhas"
    )

    engine = criar_engine()
    print("Enviando tabelas para o PostgreSQL na Aiven...")

    df_resumo.to_sql(
        "caged_resumo_nacional",
        engine,
        if_exists="replace",
        index=False,
        method="multi",
        chunksize=5_000,
    )
    df_motivos.to_sql(
        "caged_motivos_movimentacao",
        engine,
        if_exists="replace",
        index=False,
        method="multi",
        chunksize=5_000,
    )

    with engine.connect() as conn:
        totais = conn.execute(
            text(
                """
                SELECT
                    SUM(admissoes) AS admissoes,
                    SUM(desligamentos) AS desligamentos,
                    SUM(saldo) AS saldo,
                    pg_size_pretty(pg_database_size(current_database())) AS tamanho_banco
                FROM caged_resumo_nacional;
                """
            )
        ).mappings().one()

    duracao = time.time() - inicio
    print("\n--- CARGA CONCLUÍDA COM SUCESSO ---")
    print(f"Linhas brutas processadas: {total_linhas_lidas:,}")
    print(f"Admissões:                 {totais['admissoes']:,}")
    print(f"Desligamentos:             {totais['desligamentos']:,}")
    print(f"Saldo líquido:             {totais['saldo']:,}")
    print(f"Espaço usado na Aiven:     {totais['tamanho_banco']}")
    print(f"Tempo total:               {duracao:.1f}s")


if __name__ == "__main__":
    executar_etl()