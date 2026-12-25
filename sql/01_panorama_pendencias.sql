-- Pergunta: quantos contratos ativos têm pendência, de que tipo e quanto dinheiro está envolvido?
-- Um contrato pode ter mais de uma pendência, por isso as linhas não devem ser somadas.
WITH certidao_atual AS (
    -- Validade mais recente de cada fornecedor em cada um dos 5 tipos exigidos
    SELECT cod_fornecedor, tipo_certidao, MAX(data_validade) AS validade
    FROM certidoes
    GROUP BY cod_fornecedor, tipo_certidao
),
fornecedor AS (
    SELECT
        f.cod_fornecedor,
        f.situacao_cadastral,
        SUM(CASE WHEN ca.validade >= p.data_base THEN 0 ELSE 1 END) AS certidoes_pendentes
    FROM fornecedores AS f
    CROSS JOIN tipos_certidao AS t
    CROSS JOIN parametros AS p
    LEFT JOIN certidao_atual AS ca
           ON ca.cod_fornecedor = f.cod_fornecedor AND ca.tipo_certidao = t.tipo_certidao
    GROUP BY f.cod_fornecedor, f.situacao_cadastral
),
contrato AS (
    SELECT
        c.cod_contrato,
        c.valor_original + COALESCE((SELECT SUM(a.valor_acrescimo) FROM aditivos AS a WHERE a.cod_contrato = c.cod_contrato), 0) AS valor_atual,
        COALESCE((SELECT SUM(a.valor_acrescimo) FROM aditivos AS a WHERE a.cod_contrato = c.cod_contrato), 0) / c.valor_original AS acrescimo,
        COALESCE((SELECT MAX(a.nova_data_fim) FROM aditivos AS a WHERE a.cod_contrato = c.cod_contrato), c.data_fim_original)    AS fim_atual,
        f.certidoes_pendentes,
        f.situacao_cadastral
    FROM contratos AS c
    JOIN fornecedor AS f ON f.cod_fornecedor = c.cod_fornecedor
    WHERE c.status = 'Ativo'
),
marcado AS (
    SELECT
        valor_atual,
        CASE WHEN certidoes_pendentes > 0          THEN 1 ELSE 0 END AS certidao,
        CASE WHEN situacao_cadastral <> 'Ativa'    THEN 1 ELSE 0 END AS cadastro,
        CASE WHEN acrescimo > p.limite_aditivo     THEN 1 ELSE 0 END AS aditivo,
        CASE WHEN fim_atual < p.data_base          THEN 1 ELSE 0 END AS prazo
    FROM contrato
    CROSS JOIN parametros AS p
)
SELECT 'Contratos ativos' AS situacao, COUNT(*) AS contratos, ROUND(SUM(valor_atual), 2) AS valor_atual FROM marcado
UNION ALL SELECT 'Com alguma pendência',               COUNT(*), ROUND(SUM(valor_atual), 2) FROM marcado WHERE certidao + cadastro + aditivo + prazo > 0
UNION ALL SELECT 'Certidão vencida ou ausente',        COUNT(*), ROUND(SUM(valor_atual), 2) FROM marcado WHERE certidao = 1
UNION ALL SELECT 'Aditivos acima do limite',           COUNT(*), ROUND(SUM(valor_atual), 2) FROM marcado WHERE aditivo = 1
UNION ALL SELECT 'Prazo vencido e contrato ativo',     COUNT(*), ROUND(SUM(valor_atual), 2) FROM marcado WHERE prazo = 1
UNION ALL SELECT 'Fornecedor com cadastro irregular',  COUNT(*), ROUND(SUM(valor_atual), 2) FROM marcado WHERE cadastro = 1;
