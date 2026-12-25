-- Pergunta: quais certidões estão vencidas, ausentes ou perto de vencer entre os fornecedores com contrato ativo?
-- O CROSS JOIN cria a lista completa de exigências (fornecedor x tipo). Sem ele, a certidão nunca entregue não apareceria.
WITH exigencia AS (
    SELECT DISTINCT c.cod_fornecedor, t.tipo_certidao
    FROM contratos AS c
    CROSS JOIN tipos_certidao AS t
    WHERE c.status = 'Ativo'
),
situacao AS (
    SELECT
        e.tipo_certidao,
        CASE
            WHEN MAX(ce.data_validade) IS NULL                         THEN 'Ausente'
            WHEN MAX(ce.data_validade) < p.data_base                   THEN 'Vencida'
            WHEN MAX(ce.data_validade) <= DATE(p.data_base, '+15 days') THEN 'Vence em 15 dias'
            ELSE 'Válida'
        END AS situacao
    FROM exigencia AS e
    CROSS JOIN parametros AS p
    LEFT JOIN certidoes AS ce
           ON ce.cod_fornecedor = e.cod_fornecedor AND ce.tipo_certidao = e.tipo_certidao
    GROUP BY e.cod_fornecedor, e.tipo_certidao
)
SELECT
    tipo_certidao,
    COUNT(*)                                                       AS exigidas,
    SUM(CASE WHEN situacao = 'Vencida' THEN 1 ELSE 0 END)          AS vencidas,
    SUM(CASE WHEN situacao = 'Ausente' THEN 1 ELSE 0 END)          AS ausentes,
    SUM(CASE WHEN situacao = 'Vence em 15 dias' THEN 1 ELSE 0 END) AS vencem_em_15_dias,
    ROUND(100.0 * SUM(CASE WHEN situacao IN ('Vencida', 'Ausente') THEN 1 ELSE 0 END) / COUNT(*), 1) AS pendentes_pct
FROM situacao
GROUP BY tipo_certidao
ORDER BY pendentes_pct DESC;
