-- Pergunta: quanto foi pago a fornecedores que estavam com certidão vencida ou ausente no dia do pagamento?
-- A subconsulta com NOT EXISTS procura um tipo de certidão sem documento válido naquela data.
WITH pagamento AS (
    -- Regular = tinha os 5 tipos de certidão válidos no dia do pagamento, e não na data de hoje
    SELECT
        pg.id_pagamento,
        pg.data_pagamento,
        pg.valor_pago,
        pg.conferencia_documental,
        o.uf,
        CASE WHEN EXISTS (
            SELECT 1
            FROM tipos_certidao AS t
            WHERE NOT EXISTS (
                SELECT 1
                FROM certidoes AS ce
                WHERE ce.cod_fornecedor = c.cod_fornecedor
                  AND ce.tipo_certidao = t.tipo_certidao
                  AND pg.data_pagamento BETWEEN ce.data_emissao AND ce.data_validade
            )
        ) THEN 1 ELSE 0 END AS irregular
    FROM pagamentos AS pg
    JOIN contratos  AS c ON c.cod_contrato = pg.cod_contrato
    JOIN obras      AS o ON o.cod_obra = c.cod_obra
)
SELECT
    STRFTIME('%Y', data_pagamento)                                  AS ano,
    uf,
    ROUND(SUM(valor_pago), 2)                                       AS total_pago,
    ROUND(SUM(valor_pago * irregular), 2)                           AS pago_irregular,
    ROUND(100.0 * SUM(valor_pago * irregular) / SUM(valor_pago), 1) AS irregular_pct
FROM pagamento
GROUP BY ano, uf
ORDER BY ano, uf;
