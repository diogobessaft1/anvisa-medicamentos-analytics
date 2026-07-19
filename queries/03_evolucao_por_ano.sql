-- 03 - Evolucao do volume de registros por ano, quebrado por categoria
--
-- Coluna usada: ano_registro, derivada de DATA_FINALIZACAO_PROCESSO
-- (data de finalizacao do processo de registro). O dataset nao possui uma
-- "data de registro" explicita; essa e a data que marca a conclusao do
-- processo, portanto o proxy mais fiel para o ano do registro.
--
-- Restrito aos ultimos 25 anos para manter a serie legivel; anos nulos ou
-- implausiveis ja foram descartados na transformacao.

SELECT
    ano_registro,
    COALESCE(categoria_regulatoria, 'Não informado')    AS categoria,
    COUNT(*)                                            AS total_registros,
    SUM(COUNT(*)) OVER (PARTITION BY ano_registro)      AS total_no_ano,
    ROUND(
        100.0 * COUNT(*) / SUM(COUNT(*)) OVER (PARTITION BY ano_registro),
        2
    )                                                   AS pct_no_ano
FROM medicamentos
WHERE ano_registro IS NOT NULL
  AND ano_registro >= (SELECT MAX(ano_registro) - 25 FROM medicamentos)
GROUP BY ano_registro, categoria
ORDER BY ano_registro DESC, total_registros DESC;
