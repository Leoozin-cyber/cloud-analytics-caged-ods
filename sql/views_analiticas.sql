-- Índices para acelerar os filtros dinâmicos do dashboard
CREATE INDEX IF NOT EXISTS idx_caged_resumo_uf ON caged_resumo_nacional (uf_sigla);
CREATE INDEX IF NOT EXISTS idx_caged_resumo_regiao ON caged_resumo_nacional (regiao);
CREATE INDEX IF NOT EXISTS idx_caged_resumo_secao ON caged_resumo_nacional (secao_nome);
CREATE INDEX IF NOT EXISTS idx_caged_resumo_ods ON caged_resumo_nacional (sexo_desc, raca_cor_desc);
CREATE INDEX IF NOT EXISTS idx_caged_motivos_uf ON caged_motivos_movimentacao (uf_sigla);

-- View 1: Recorte Interseccional (ODS 5 - Gênero x ODS 18 - Raça/Cor)
-- Nota metodológica: segue critério do IBGE agrupando Pretos e Pardos como População Negra
CREATE OR REPLACE VIEW vw_interseccional_ods AS
SELECT
    CASE
        WHEN sexo_desc = 'Feminino'  AND raca_cor_desc IN ('Preta', 'Parda') THEN 'Mulheres Negras'
        WHEN sexo_desc = 'Feminino'  AND raca_cor_desc = 'Branca'            THEN 'Mulheres Brancas'
        WHEN sexo_desc = 'Masculino' AND raca_cor_desc IN ('Preta', 'Parda') THEN 'Homens Negros'
        WHEN sexo_desc = 'Masculino' AND raca_cor_desc = 'Branca'            THEN 'Homens Brancos'
        WHEN raca_cor_desc = 'Indígena'                                      THEN 'Pessoas Indígenas'
        WHEN raca_cor_desc = 'Amarela'                                       THEN 'Pessoas Amarelas'
        ELSE 'Não informado / Outros'
    END AS grupo_interseccional,
    sexo_desc,
    raca_cor_desc,
    SUM(admissoes) AS admissoes,
    SUM(desligamentos) AS desligamentos,
    SUM(saldo) AS saldo,
    SUM(total_movimentacoes) AS total_movimentacoes,
    ROUND((SUM(soma_salario)::numeric / NULLIF(SUM(qtd_salario_valido), 0)), 2) AS salario_medio,
    ROUND((SUM(desligamentos)::numeric * 100.0 / NULLIF(SUM(admissoes), 0)), 2) AS razao_deslig_adm_pct
FROM caged_resumo_nacional
GROUP BY 1, sexo_desc, raca_cor_desc;

-- View 2: Rotatividade e Remuneração por Setor Econômico (CNAE)
CREATE OR REPLACE VIEW vw_turnover_setorial AS
SELECT
    secao_codigo,
    secao_nome,
    SUM(admissoes) AS admissoes,
    SUM(desligamentos) AS desligamentos,
    SUM(saldo) AS saldo,
    SUM(total_movimentacoes) AS total_movimentacoes,
    ROUND((SUM(soma_salario)::numeric / NULLIF(SUM(qtd_salario_valido), 0)), 2) AS salario_medio,
    ROUND((SUM(desligamentos)::numeric * 100.0 / NULLIF(SUM(admissoes), 0)), 2) AS razao_deslig_adm_pct
FROM caged_resumo_nacional
GROUP BY secao_codigo, secao_nome
ORDER BY total_movimentacoes DESC;

-- View 3: Panorama Geográfico por Região e UF
CREATE OR REPLACE VIEW vw_panorama_uf AS
SELECT
    regiao,
    uf_sigla,
    SUM(admissoes) AS admissoes,
    SUM(desligamentos) AS desligamentos,
    SUM(saldo) AS saldo,
    SUM(total_movimentacoes) AS total_movimentacoes,
    ROUND((SUM(soma_salario)::numeric / NULLIF(SUM(qtd_salario_valido), 0)), 2) AS salario_medio
FROM caged_resumo_nacional
GROUP BY regiao, uf_sigla
ORDER BY saldo DESC;