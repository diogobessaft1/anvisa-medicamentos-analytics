-- 01 - Top 20 laboratorios/empresas com mais registros de medicamentos
--
-- Coluna usada: nome_empresa (derivada de EMPRESA_DETENTORA_REGISTRO, que na
-- origem vem como "CNPJ - RAZAO SOCIAL"). O dataset nao tem uma coluna isolada
-- de laboratorio, entao a empresa detentora do registro e o equivalente mais
-- proximo. O CNPJ e mantido para desambiguar razoes sociais parecidas.

SELECT
    nome_empresa,
    cnpj_empresa,
    COUNT(*)                                                   AS total_registros,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2)         AS pct_do_total,
    COUNT(*) FILTER (WHERE situacao_registro = 'Ativo')        AS registros_ativos,
    COUNT(DISTINCT categoria_regulatoria)                      AS categorias_distintas
FROM medicamentos
GROUP BY nome_empresa, cnpj_empresa
ORDER BY total_registros DESC
LIMIT 20;
