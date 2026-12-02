# Dinâmica de Emprego Formal, Turnover Setorial e Interseccionalidade (ODS 5 & ODS 18)

Projeto prático da disciplina de **Computação em Nuvem / Engenharia de Software** com foco na construção de um pipeline de Engenharia e Análise de Dados 100% em camada gratuita (*Free Tier*), utilizando **Terraform**, **Aiven for PostgreSQL** e **Streamlit Community Cloud**.

- **Tema:** 8 — Dinâmica de Emprego Formal e Turnover Setorial sob recorte interseccional (ODS 5: Igualdade de Gênero e ODS 18: Igualdade Étnico-Racial).
- **Base Pública Oficial:** Microdados de Movimentações do **Novo CAGED** (Ministério do Trabalho e Emprego — PDET), competência `202610` (4.212.133 registros processados).
- **Dashboard Online:** *https://cloud-analytics-caged-ods-mqrwfpf9z2dhhqb5i95pjg.streamlit.app/*
- **Integrantes:** *Alex Augusto da Cruz Gomes Júnior e Leonardo Góes Santos Cavalcante*

---

## 1. Arquitetura da Solução (Free Tier)

```mermaid
flowchart LR
    A["Novo CAGED (PDET/MTE)<br/>Microdados .txt (4,2M linhas)"] --> B["ETL em Python (Pandas)<br/>Leitura em chunks, limpeza e agregação"]
    T["Terraform (IaC)<br/>aiven/aiven provider"] -. Provisiona .-> C
    B -->|"SQLAlchemy + Psycopg2 (SSL)"| C[("Aiven for PostgreSQL<br/>Free Tier: free-1-1gb | 13 MB usados")]
    C --> D["Modelagem SQL<br/>Índices + Views Analíticas"]
    D --> E["Dashboard Interativo<br/>Streamlit + Plotly (Streamlit Cloud)"]