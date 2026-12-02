import os
import pandas as pd
import plotly.express as px
import streamlit as st
from dotenv import load_dotenv
from sqlalchemy import create_engine

load_dotenv()

st.set_page_config(
    page_title="Novo CAGED — Turnover e Interseccionalidade (ODS 5 & 18)",
    page_icon="📊",
    layout="wide",
)


def obter_database_url() -> str:
    url = os.getenv("DATABASE_URL")
    if not url:
        try:
            url = st.secrets["DATABASE_URL"]
        except Exception:
            url = None
    if not url:
        st.error("DATABASE_URL não encontrada no .env ou em st.secrets.")
        st.stop()
    return url.replace("postgres://", "postgresql+psycopg2://", 1)


@st.cache_data(ttl=600, show_spinner="Consultando PostgreSQL na Aiven...")
def carregar_dados():
    engine = create_engine(obter_database_url())
    df_resumo = pd.read_sql("SELECT * FROM caged_resumo_nacional", engine)
    df_motivos = pd.read_sql("SELECT * FROM caged_motivos_movimentacao", engine)
    df_view_ods = pd.read_sql("SELECT * FROM vw_interseccional_ods", engine)
    engine.dispose()
    return df_resumo, df_motivos, df_view_ods


def fmt_int(valor: float) -> str:
    return f"{int(valor):,}".replace(",", ".")


def fmt_moeda(valor: float) -> str:
    return f"R$ {valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def classificar_grupo_ods(df: pd.DataFrame) -> pd.Series:
    def _classificar(row):
        sexo = row["sexo_desc"]
        raca = row["raca_cor_desc"]
        if sexo == "Feminino" and raca in ("Preta", "Parda"):
            return "Mulheres Negras"
        if sexo == "Feminino" and raca == "Branca":
            return "Mulheres Brancas"
        if sexo == "Masculino" and raca in ("Preta", "Parda"):
            return "Homens Negros"
        if sexo == "Masculino" and raca == "Branca":
            return "Homens Brancos"
        if raca == "Indígena":
            return "Pessoas Indígenas"
        if raca == "Amarela":
            return "Pessoas Amarelas"
        return "Não informado / Outros"

    return df.apply(_classificar, axis=1)


df_resumo, df_motivos, df_view_ods = carregar_dados()

# --- BARRA LATERAL (FILTROS DINÂMICOS) ---
st.sidebar.title("Filtros Analíticos")

regioes = sorted(df_resumo["regiao"].dropna().unique())
sel_regioes = st.sidebar.multiselect("Região", regioes, default=[])

df_uf_opcoes = df_resumo if not sel_regioes else df_resumo[df_resumo["regiao"].isin(sel_regioes)]
ufs = sorted(df_uf_opcoes["uf_sigla"].dropna().unique())
sel_ufs = st.sidebar.multiselect("UF", ufs, default=[])

setores = sorted(df_resumo["secao_nome"].dropna().unique())
sel_setores = st.sidebar.multiselect("Setor Econômico (CNAE)", setores, default=[])

sexos = sorted(df_resumo["sexo_desc"].dropna().unique())
sel_sexos = st.sidebar.multiselect("Sexo", sexos, default=[])

racas = sorted(df_resumo["raca_cor_desc"].dropna().unique())
sel_racas = st.sidebar.multiselect("Raça/Cor", racas, default=[])

faixas = ["Até 17", "18 a 24", "25 a 29", "30 a 39", "40 a 49", "50 a 64", "65+", "Não informado"]
faixas_disponiveis = [f for f in faixas if f in df_resumo["faixa_etaria"].unique()]
sel_faixas = st.sidebar.multiselect("Faixa Etária", faixas_disponiveis, default=[])

ocultar_ni = st.sidebar.checkbox(
    "Ocultar 'Não informado / Não identificado' nos gráficos ODS",
    value=True,
)

# Aplicação dos filtros
df_f = df_resumo.copy()
df_m = df_motivos.copy()

if sel_regioes:
    df_f = df_f[df_f["regiao"].isin(sel_regioes)]
    df_m = df_m[df_m["regiao"].isin(sel_regioes)]
if sel_ufs:
    df_f = df_f[df_f["uf_sigla"].isin(sel_ufs)]
    df_m = df_m[df_m["uf_sigla"].isin(sel_ufs)]
if sel_setores:
    df_f = df_f[df_f["secao_nome"].isin(sel_setores)]
    df_m = df_m[df_m["secao_nome"].isin(sel_setores)]
if sel_sexos:
    df_f = df_f[df_f["sexo_desc"].isin(sel_sexos)]
    df_m = df_m[df_m["sexo_desc"].isin(sel_sexos)]
if sel_racas:
    df_f = df_f[df_f["raca_cor_desc"].isin(sel_racas)]
if sel_faixas:
    df_f = df_f[df_f["faixa_etaria"].isin(sel_faixas)]

# --- CABEÇALHO ---
competencias = sorted(df_resumo["competencia"].dropna().unique())
comp_label = ", ".join(competencias)
st.title("Dinâmica de Emprego Formal, Turnover Setorial e ODS 5 & 18")
st.caption(
    f"Fonte: Microdados Novo CAGED (Competência {comp_label}) | "
    "Infraestrutura: Terraform + Aiven PostgreSQL (Free Tier)"
)

if df_f.empty:
    st.warning("Nenhum dado encontrado para a combinação de filtros selecionada.")
    st.stop()

# --- KPIs GERAIS ---
total_adm = df_f["admissoes"].sum()
total_desl = df_f["desligamentos"].sum()
total_saldo = df_f["saldo"].sum()
soma_sal = df_f["soma_salario"].sum()
qtd_sal = df_f["qtd_salario_valido"].sum()
salario_medio = (soma_sal / qtd_sal) if qtd_sal > 0 else 0.0
razao_desl = (total_desl / total_adm * 100) if total_adm > 0 else 0.0

c1, c2, c3, c4, c5 = st.columns([1.05, 1.05, 0.9, 1.35, 0.95])
c1.metric("Admissões", fmt_int(total_adm))
c2.metric("Desligamentos", fmt_int(total_desl))
c3.metric("Saldo Líquido", f"{'+' if total_saldo > 0 else ''}{fmt_int(total_saldo)}")
c4.metric("Salário Médio", fmt_moeda(salario_medio))
c5.metric("Deslig. / Admissões", f"{razao_desl:.1f}%")

st.divider()

# --- ABAS ANALÍTICAS ---
aba_ods, aba_setor, aba_geo, aba_motivos = st.tabs([
    "ODS 5 & 18 — Interseccionalidade",
    "Setores e Turnover",
    "Panorama Nacional",
    "Motivos de Movimentação",
])

# ==============================================================================
# ABA 1: INTERSECCIONALIDADE (GÊNERO x RAÇA/COR)
# ==============================================================================
with aba_ods:
    df_ods = df_f.copy()
    if ocultar_ni:
        df_ods = df_ods[
            ~df_ods["sexo_desc"].isin(["Não identificado"])
            & ~df_ods["raca_cor_desc"].isin(["Não informada", "Não identificado"])
        ]

    if df_ods.empty:
        st.info("Desmarque a opção de ocultar 'Não informado' na barra lateral para visualizar este recorte.")
    else:
        df_ods["grupo_interseccional"] = classificar_grupo_ods(df_ods)

        df_grupos = (
            df_ods.groupby("grupo_interseccional", as_index=False)[
                ["admissoes", "desligamentos", "saldo", "total_movimentacoes", "soma_salario", "qtd_salario_valido"]
            ]
            .sum()
        )
        df_grupos["salario_medio"] = df_grupos.apply(
            lambda r: r["soma_salario"] / r["qtd_salario_valido"] if r["qtd_salario_valido"] > 0 else 0.0,
            axis=1,
        )
        df_grupos["razao_deslig_adm_pct"] = df_grupos.apply(
            lambda r: (r["desligamentos"] / r["admissoes"] * 100) if r["admissoes"] > 0 else 0.0,
            axis=1,
        )

        # KPIs de GAP Interseccional (Homens Brancos vs Mulheres Negras)
        sal_dict = df_grupos.set_index("grupo_interseccional")["salario_medio"].to_dict()
        sal_hb = sal_dict.get("Homens Brancos", 0.0)
        sal_mn = sal_dict.get("Mulheres Negras", 0.0)
        sal_mb = sal_dict.get("Mulheres Brancas", 0.0)
        sal_hn = sal_dict.get("Homens Negros", 0.0)

        gap_pct = ((sal_mn - sal_hb) / sal_hb * 100) if (sal_hb > 0 and sal_mn > 0) else None

        st.subheader("Disparidade Salarial Interseccional (Gênero × Raça/Cor)")
        k1, k2, k3, k4 = st.columns(4)
        k1.metric("Homens Brancos", fmt_moeda(sal_hb) if sal_hb > 0 else "N/A")
        k2.metric("Mulheres Brancas", fmt_moeda(sal_mb) if sal_mb > 0 else "N/A")
        k3.metric("Homens Negros", fmt_moeda(sal_hn) if sal_hn > 0 else "N/A")
        k4.metric(
            "Mulheres Negras",
            fmt_moeda(sal_mn) if sal_mn > 0 else "N/A",
            delta=f"{gap_pct:.1f}% vs. Homens Brancos" if gap_pct is not None else None,
            delta_color="normal",
        )

        col_i1, col_i2 = st.columns(2)

        # Gráfico 1: Barras Agrupadas Sexo x Raça/Cor (Salário Médio)
        df_cruz = (
            df_ods.groupby(["raca_cor_desc", "sexo_desc"], as_index=False)[
                ["admissoes", "desligamentos", "saldo", "soma_salario", "qtd_salario_valido"]
            ]
            .sum()
        )
        df_cruz["salario_medio"] = df_cruz.apply(
            lambda r: r["soma_salario"] / r["qtd_salario_valido"] if r["qtd_salario_valido"] > 0 else 0.0,
            axis=1,
        )
        df_cruz["razao_deslig_adm_pct"] = df_cruz.apply(
            lambda r: (r["desligamentos"] / r["admissoes"] * 100) if r["admissoes"] > 0 else 0.0,
            axis=1,
        )

        fig_sal_cruz = px.bar(
            df_cruz.sort_values("salario_medio", ascending=False),
            x="raca_cor_desc",
            y="salario_medio",
            color="sexo_desc",
            barmode="group",
            text_auto=".0f",
            color_discrete_map={"Masculino": "#1565C0", "Feminino": "#AD1457"},
            title="Salário Médio por Raça/Cor e Sexo (R$)",
            labels={"raca_cor_desc": "Raça/Cor", "salario_medio": "Salário Médio (R$)", "sexo_desc": "Sexo"},
        )
        col_i1.plotly_chart(fig_sal_cruz, width="stretch")

        # Gráfico 2: Heatmap Interseccional (Salário Médio)
        matriz_sal = df_cruz.pivot(index="raca_cor_desc", columns="sexo_desc", values="salario_medio")
        fig_heat = px.imshow(
            matriz_sal,
            text_auto=",.2f",
            aspect="auto",
            color_continuous_scale="YlGnBu",
            title="Mapa de Calor — Salário Médio (Raça/Cor × Sexo)",
            labels={"x": "Sexo", "y": "Raça/Cor", "color": "Salário (R$)"},
        )
        col_i2.plotly_chart(fig_heat, width="stretch")

        col_i3, col_i4 = st.columns(2)

        # Gráfico 3: Pressão de Rotatividade (Deslig./Adm.) por Grupo Interseccional
        ordem_grupos = [
            "Mulheres Negras",
            "Mulheres Brancas",
            "Homens Negros",
            "Homens Brancos",
            "Pessoas Indígenas",
            "Pessoas Amarelas",
        ]
        df_g_plot = df_grupos[df_grupos["grupo_interseccional"].isin(ordem_grupos)].copy()

        fig_rot_ods = px.bar(
            df_g_plot.sort_values("razao_deslig_adm_pct", ascending=True),
            x="razao_deslig_adm_pct",
            y="grupo_interseccional",
            orientation="h",
            text_auto=".1f",
            color="razao_deslig_adm_pct",
            color_continuous_scale="OrRd",
            title="Índice de Desligamentos / Admissões (%) por Perfil Interseccional",
            labels={
                "razao_deslig_adm_pct": "Desligamentos / Admissões (%)",
                "grupo_interseccional": "Perfil Interseccional",
            },
        )
        fig_rot_ods.add_vline(x=100, line_dash="dash", line_color="gray")
        fig_rot_ods.update_layout(showlegend=False)
        col_i3.plotly_chart(fig_rot_ods, width="stretch")

        # Gráfico 4: Saldo Líquido por Perfil Interseccional
        df_g_saldo = df_g_plot.sort_values("saldo", ascending=True)
        df_g_saldo["situacao"] = df_g_saldo["saldo"].apply(lambda x: "Positivo" if x >= 0 else "Negativo")
        fig_saldo_ods = px.bar(
            df_g_saldo,
            x="saldo",
            y="grupo_interseccional",
            orientation="h",
            color="situacao",
            color_discrete_map={"Positivo": "#2E7D32", "Negativo": "#C62828"},
            title="Saldo Líquido de Empregos por Perfil Interseccional",
            labels={"saldo": "Saldo Líquido", "grupo_interseccional": "Perfil Interseccional"},
        )
        fig_saldo_ods.update_layout(showlegend=False)
        col_i4.plotly_chart(fig_saldo_ods, width="stretch")

        # Tabela direta da View SQL no PostgreSQL da Aiven
        with st.expander("Consultar View SQL consolidada na Aiven (vw_interseccional_ods — Brasil inteiro)"):
            st.dataframe(
                df_view_ods.sort_values("total_movimentacoes", ascending=False),
                width="stretch",
                hide_index=True,
            )

# ==============================================================================
# ABA 2: SETORES E TURNOVER
# ==============================================================================
with aba_setor:
    df_set = (
        df_f.groupby("secao_nome", as_index=False)[
            ["admissoes", "desligamentos", "saldo", "total_movimentacoes", "soma_salario", "qtd_salario_valido"]
        ]
        .sum()
    )
    df_set["salario_medio"] = df_set.apply(
        lambda r: r["soma_salario"] / r["qtd_salario_valido"] if r["qtd_salario_valido"] > 0 else 0.0,
        axis=1,
    )
    df_set["razao_deslig_adm_pct"] = df_set.apply(
        lambda r: (r["desligamentos"] / r["admissoes"] * 100) if r["admissoes"] > 0 else 0.0,
        axis=1,
    )

    col_s1, col_s2 = st.columns(2)

    df_set_saldo = df_set.sort_values("saldo", ascending=True)
    df_set_saldo["situacao"] = df_set_saldo["saldo"].apply(lambda x: "Positivo" if x >= 0 else "Negativo")
    fig_set_saldo = px.bar(
        df_set_saldo,
        x="saldo",
        y="secao_nome",
        orientation="h",
        color="situacao",
        color_discrete_map={"Positivo": "#2E7D32", "Negativo": "#C62828"},
        title="Saldo Líquido por Setor Econômico",
        labels={"saldo": "Saldo", "secao_nome": "Setor"},
        height=620,
    )
    fig_set_saldo.update_layout(showlegend=False)
    col_s1.plotly_chart(fig_set_saldo, width="stretch")

    df_set_vol = df_set.sort_values("total_movimentacoes", ascending=True).tail(15)
    fig_set_vol = px.bar(
        df_set_vol,
        x="total_movimentacoes",
        y="secao_nome",
        orientation="h",
        color="salario_medio",
        color_continuous_scale="Blues",
        title="Top 15 Setores por Volume de Rotatividade (cor = Salário Médio)",
        labels={
            "total_movimentacoes": "Total de Movimentações",
            "secao_nome": "Setor",
            "salario_medio": "Salário Médio (R$)",
        },
        height=620,
    )
    col_s2.plotly_chart(fig_set_vol, width="stretch")

    st.subheader("Tabela Detalhada por Setor")
    tabela_set = df_set.sort_values("total_movimentacoes", ascending=False)[
        ["secao_nome", "admissoes", "desligamentos", "saldo", "razao_deslig_adm_pct", "salario_medio"]
    ].rename(
        columns={
            "secao_nome": "Setor",
            "admissoes": "Admissões",
            "desligamentos": "Desligamentos",
            "saldo": "Saldo",
            "razao_deslig_adm_pct": "Deslig./Adm. (%)",
            "salario_medio": "Salário Médio (R$)",
        }
    )
    st.dataframe(
        tabela_set.style.format({"Salário Médio (R$)": "R$ {:,.2f}", "Deslig./Adm. (%)": "{:.1f}%"}),
        width="stretch",
        hide_index=True,
    )

# ==============================================================================
# ABA 3: PANORAMA NACIONAL E FAIXA ETÁRIA
# ==============================================================================
with aba_geo:
    col_a, col_b = st.columns([3, 2])

    df_uf = (
        df_f.groupby("uf_sigla", as_index=False)[["admissoes", "desligamentos", "saldo", "total_movimentacoes"]]
        .sum()
        .sort_values("saldo", ascending=True)
    )
    df_uf["situacao"] = df_uf["saldo"].apply(lambda x: "Positivo" if x >= 0 else "Negativo")

    fig_uf = px.bar(
        df_uf,
        x="saldo",
        y="uf_sigla",
        orientation="h",
        color="situacao",
        color_discrete_map={"Positivo": "#2E7D32", "Negativo": "#C62828"},
        title="Saldo Líquido de Empregos por UF",
        labels={"saldo": "Saldo Líquido", "uf_sigla": "UF"},
        height=580,
    )
    fig_uf.update_layout(showlegend=False)
    col_a.plotly_chart(fig_uf, width="stretch")

    df_reg = (
        df_f.groupby("regiao", as_index=False)[["admissoes", "desligamentos", "saldo"]]
        .sum()
        .sort_values("admissoes", ascending=False)
    )
    df_reg_melt = df_reg.melt(
        id_vars="regiao",
        value_vars=["admissoes", "desligamentos"],
        var_name="tipo",
        value_name="quantidade",
    )
    df_reg_melt["tipo"] = df_reg_melt["tipo"].map({"admissoes": "Admissões", "desligamentos": "Desligamentos"})

    fig_reg = px.bar(
        df_reg_melt,
        x="regiao",
        y="quantidade",
        color="tipo",
        barmode="group",
        color_discrete_map={"Admissões": "#1565C0", "Desligamentos": "#EF6C00"},
        title="Admissões vs. Desligamentos por Região",
        labels={"regiao": "Região", "quantidade": "Movimentações", "tipo": "Tipo"},
        height=580,
    )
    col_b.plotly_chart(fig_reg, width="stretch")

    df_idade = (
        df_f.groupby("faixa_etaria", as_index=False)[["admissoes", "desligamentos", "saldo"]]
        .sum()
    )
    df_idade["ordem"] = df_idade["faixa_etaria"].apply(lambda x: faixas.index(x) if x in faixas else 99)
    df_idade = df_idade.sort_values("ordem")

    fig_idade = px.bar(
        df_idade,
        x="faixa_etaria",
        y="saldo",
        color="saldo",
        color_continuous_scale=["#C62828", "#EEEEEE", "#2E7D32"],
        color_continuous_midpoint=0,
        title="Saldo Líquido por Faixa Etária",
        labels={"faixa_etaria": "Faixa Etária", "saldo": "Saldo Líquido"},
    )
    st.plotly_chart(fig_idade, width="stretch")

# ==============================================================================
# ABA 4: MOTIVOS DE MOVIMENTAÇÃO
# ==============================================================================
with aba_motivos:
    if sel_racas or sel_faixas:
        st.info("Nota: os filtros de Raça/Cor e Faixa Etária não se aplicam à tabela de motivos de movimentação.")

    df_mot = (
        df_m.groupby(["tipo_mov_desc", "sexo_desc"], as_index=False)[["total_movimentacoes"]]
        .sum()
    )
    ordem_mot = (
        df_mot.groupby("tipo_mov_desc")["total_movimentacoes"]
        .sum()
        .sort_values(ascending=True)
        .index.tolist()
    )

    fig_mot = px.bar(
        df_mot,
        x="total_movimentacoes",
        y="tipo_mov_desc",
        color="sexo_desc",
        orientation="h",
        category_orders={"tipo_mov_desc": ordem_mot},
        color_discrete_map={"Masculino": "#1565C0", "Feminino": "#AD1457", "Não identificado": "#9E9E9E"},
        title="Motivos de Admissão e Desligamento por Sexo",
        labels={"total_movimentacoes": "Quantidade", "tipo_mov_desc": "Tipo de Movimentação", "sexo_desc": "Sexo"},
        height=600,
    )
    st.plotly_chart(fig_mot, width="stretch")