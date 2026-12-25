-- Pergunta: a conferência documental antes do pagamento evita irregularidade, e onde ela deixou de ser feita?
-- Abril de 2026 é o mês em que a taxa de conferência cai nas obras do DF.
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
    uf,
    CASE WHEN data_pagamento < '2026-04-01' THEN '1. Até mar/2026' ELSE '2. Desde abr/2026' END AS periodo,
    COUNT(*)                                                                                       AS pagamentos,
    ROUND(100.0 * AVG(CASE WHEN conferencia_documental = 'Sim' THEN 1 ELSE 0 END), 1)              AS conferidos_pct,
    ROUND(100.0 * AVG(CASE WHEN conferencia_documental = 'Sim' THEN irregular END), 1)             AS irregulares_com_conferencia_pct,
    ROUND(100.0 * AVG(CASE WHEN conferencia_documental = 'Não' THEN irregular END), 1)             AS irregulares_sem_conferencia_pct,
    ROUND(SUM(valor_pago * irregular), 2)                                                          AS pago_irregular
FROM pagamento
GROUP BY uf, periodo
ORDER BY uf, periodo;
