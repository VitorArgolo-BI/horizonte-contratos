-- Pergunta: quantos aditivos não têm aprovador ou foram assinados com o contrato já vencido?
-- MAX() OVER com a janela até a linha anterior traz o prazo que valia antes de cada aditivo.
WITH historico AS (
    SELECT
        a.*,
        o.uf,
        COALESCE(
            MAX(a.nova_data_fim) OVER (
                PARTITION BY a.cod_contrato ORDER BY a.numero_aditivo
                ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING),
            c.data_fim_original) AS fim_anterior
    FROM aditivos  AS a
    JOIN contratos AS c ON c.cod_contrato = a.cod_contrato
    JOIN obras     AS o ON o.cod_obra = c.cod_obra
)
SELECT
    uf,
    COUNT(*)                                                                                 AS aditivos,
    ROUND(SUM(valor_acrescimo), 2)                                                           AS acrescimo_total,
    SUM(CASE WHEN aprovador = 'Não informado' THEN 1 ELSE 0 END)                             AS sem_aprovador,
    ROUND(SUM(CASE WHEN aprovador = 'Não informado' THEN valor_acrescimo ELSE 0 END), 2)     AS acrescimo_sem_aprovador,
    SUM(CASE WHEN data_assinatura > fim_anterior THEN 1 ELSE 0 END)                          AS assinados_apos_vencimento
FROM historico
GROUP BY uf
ORDER BY uf;
