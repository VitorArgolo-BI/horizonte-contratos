-- Pergunta: quais contratos vencidos continuam ativos e recebendo pagamento sem aditivo de prazo?
WITH contrato AS (
    SELECT
        c.cod_contrato,
        c.cod_fornecedor,
        c.cod_obra,
        COALESCE((SELECT MAX(a.nova_data_fim) FROM aditivos AS a WHERE a.cod_contrato = c.cod_contrato), c.data_fim_original) AS fim_atual
    FROM contratos AS c
    WHERE c.status = 'Ativo'
)
SELECT
    c.cod_contrato,
    f.razao_social,
    o.nome_obra,
    c.fim_atual,
    CAST(JULIANDAY(p.data_base) - JULIANDAY(c.fim_atual) AS INTEGER) AS dias_vencido,
    COUNT(pg.id_pagamento)                                           AS pagamentos_apos_o_fim,
    ROUND(COALESCE(SUM(pg.valor_pago), 0), 2)                        AS valor_apos_o_fim
FROM contrato          AS c
CROSS JOIN parametros  AS p
JOIN fornecedores      AS f  ON f.cod_fornecedor = c.cod_fornecedor
JOIN obras             AS o  ON o.cod_obra = c.cod_obra
LEFT JOIN pagamentos   AS pg ON pg.cod_contrato = c.cod_contrato AND pg.data_pagamento > c.fim_atual
WHERE c.fim_atual < p.data_base
GROUP BY c.cod_contrato, f.razao_social, o.nome_obra, c.fim_atual, p.data_base
ORDER BY valor_apos_o_fim DESC;
