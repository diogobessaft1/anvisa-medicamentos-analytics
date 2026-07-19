-- 04 - Situacao atual dos registros
--
-- Coluna usada: situacao_registro (SITUACAO_REGISTRO na origem).
-- ATENCAO: no dataset real essa coluna assume apenas 'Ativo' e 'Inativo' --
-- nao existem os valores "vencido"/"cancelado" citados no enunciado. Para
-- recuperar parte dessa granularidade, cruzamos com data_vencimento_registro
-- (origem MMYYYY) e derivamos a vigencia: Vigente / Vencido / Sem informacao.
--
-- Bloco 1: distribuicao geral situacao x vigencia.
-- Bloco 2: Top 10 laboratorios dentro de cada situacao (window function).

-- ------------------------------------------------------------ Bloco 1
SELECT
    situacao_registro,
    CASE
        WHEN data_vencimento_registro IS NULL              THEN 'Sem informação'
        WHEN data_vencimento_registro >= CURRENT_DATE      THEN 'Vigente'
        ELSE 'Vencido'
    END                                                    AS vigencia,
    COUNT(*)                                               AS total_registros,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2)     AS pct_do_total
FROM medicamentos
GROUP BY situacao_registro, vigencia
ORDER BY total_registros DESC;

-- ------------------------------------------------------------ Bloco 2
WITH por_empresa AS (
    SELECT
        situacao_registro,
        nome_empresa,
        COUNT(*) AS total_registros
    FROM medicamentos
    GROUP BY situacao_registro, nome_empresa
),
ranqueado AS (
    SELECT
        *,
        ROW_NUMBER() OVER (
            PARTITION BY situacao_registro
            ORDER BY total_registros DESC
        ) AS posicao
    FROM por_empresa
)
SELECT
    situacao_registro,
    posicao,
    nome_empresa,
    total_registros
FROM ranqueado
WHERE posicao <= 10
ORDER BY situacao_registro, posicao;
