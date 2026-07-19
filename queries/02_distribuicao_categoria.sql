-- 02 - Distribuicao dos registros por categoria regulatoria
--
-- Coluna usada: categoria_regulatoria (CATEGORIA_REGULATORIA na origem).
-- E a coluna que carrega Generico / Similar / Novo (referencia) / Biologico etc.
-- Os rotulos foram normalizados em src/transform.py (variacoes de caixa,
-- valores truncados e um valor corrompido na origem).
-- Nulos sao exibidos como 'Nao informado' em vez de descartados.

SELECT
    COALESCE(categoria_regulatoria, 'Não informado')   AS categoria,
    COUNT(*)                                            AS total_registros,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2)  AS pct_do_total,
    COUNT(*) FILTER (WHERE situacao_registro = 'Ativo') AS registros_ativos,
    ROUND(
        100.0 * COUNT(*) FILTER (WHERE situacao_registro = 'Ativo') / COUNT(*),
        2
    )                                                   AS pct_ativos_na_categoria
FROM medicamentos
GROUP BY categoria
ORDER BY total_registros DESC;
