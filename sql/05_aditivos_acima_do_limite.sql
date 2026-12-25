-- Pergunta: em quais contratos a soma dos aditivos passou de 25% do valor original?
-- A coluna maior_aditivo_pct mostra que nenhum aditivo passa do limite sozinho: o excesso só aparece na soma.
SELECT
    c.cod_contrato,
    f.razao_social,
    o.nome_obra,
    c.status,
    c.valor_original,
    COUNT(*)                                                     AS aditivos,
    ROUND(SUM(a.valor_acrescimo), 2)                             AS acrescimo_total,
    ROUND(100.0 * MAX(a.valor_acrescimo) / c.valor_original, 1)  AS maior_aditivo_pct,
    ROUND(100.0 * SUM(a.valor_acrescimo) / c.valor_original, 1)  AS acrescimo_pct,
    ROUND(SUM(a.valor_acrescimo) - c.valor_original * (SELECT limite_aditivo FROM parametros), 2) AS valor_acima_do_limite
FROM contratos    AS c
JOIN aditivos     AS a ON a.cod_contrato = c.cod_contrato
JOIN fornecedores AS f ON f.cod_fornecedor = c.cod_fornecedor
JOIN obras        AS o ON o.cod_obra = c.cod_obra
GROUP BY c.cod_contrato, f.razao_social, o.nome_obra, c.status, c.valor_original
HAVING SUM(a.valor_acrescimo) > c.valor_original * (SELECT limite_aditivo FROM parametros)
ORDER BY acrescimo_pct DESC;
