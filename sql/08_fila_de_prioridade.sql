-- Pergunta: por quais contratos ativos a regularização deve começar?
-- Alta = fornecedor com cadastro irregular, ou duas pendências ou mais. Média = uma pendência.
-- Dentro de cada nível, vem primeiro quem ainda tem mais a receber (saldo).
WITH pendente AS (
    SELECT f.cod_fornecedor, f.razao_social, f.situacao_cadastral, COUNT(*) AS certidoes_pendentes,
           GROUP_CONCAT(t.tipo_certidao, ', ') AS quais
    FROM fornecedores AS f
    CROSS JOIN tipos_certidao AS t
    WHERE NOT EXISTS (
        SELECT 1
        FROM certidoes AS ce
        WHERE ce.cod_fornecedor = f.cod_fornecedor
          AND ce.tipo_certidao = t.tipo_certidao
          AND ce.data_validade >= (SELECT data_base FROM parametros)
    )
    GROUP BY f.cod_fornecedor, f.razao_social, f.situacao_cadastral
),
aditivo AS (
    SELECT cod_contrato, SUM(valor_acrescimo) AS acrescimo, MAX(nova_data_fim) AS novo_fim
    FROM aditivos
    GROUP BY cod_contrato
),
contrato AS (
    SELECT
        c.cod_contrato,
        f.razao_social,
        o.nome_obra,
        f.situacao_cadastral,
        COALESCE(pe.quais, '')  AS certidoes_pendentes,
        c.valor_original + COALESCE(a.acrescimo, 0)
            - COALESCE((SELECT SUM(pg.valor_pago) FROM pagamentos AS pg WHERE pg.cod_contrato = c.cod_contrato), 0) AS saldo,
        CASE WHEN pe.certidoes_pendentes > 0                                          THEN 1 ELSE 0 END AS certidao,
        CASE WHEN f.situacao_cadastral <> 'Ativa'                                     THEN 1 ELSE 0 END AS cadastro,
        CASE WHEN COALESCE(a.acrescimo, 0) / c.valor_original > p.limite_aditivo      THEN 1 ELSE 0 END AS aditivo,
        CASE WHEN COALESCE(a.novo_fim, c.data_fim_original) < p.data_base             THEN 1 ELSE 0 END AS prazo
    FROM contratos AS c
    CROSS JOIN parametros AS p
    JOIN fornecedores AS f ON f.cod_fornecedor = c.cod_fornecedor
    JOIN obras        AS o ON o.cod_obra = c.cod_obra
    LEFT JOIN pendente AS pe ON pe.cod_fornecedor = c.cod_fornecedor
    LEFT JOIN aditivo  AS a  ON a.cod_contrato = c.cod_contrato
    WHERE c.status = 'Ativo'
)
SELECT
    CASE
        WHEN cadastro = 1 OR certidao + aditivo + prazo >= 2 THEN 'Alta'
        ELSE 'Média'
    END AS prioridade,
    cod_contrato,
    razao_social,
    nome_obra,
    certidao + cadastro + aditivo + prazo AS pendencias,
    situacao_cadastral,
    certidoes_pendentes,
    CASE WHEN aditivo = 1 THEN 'Sim' ELSE 'Não' END AS aditivos_acima_do_limite,
    CASE WHEN prazo = 1 THEN 'Sim' ELSE 'Não' END   AS prazo_vencido,
    ROUND(saldo, 2)                                 AS saldo
FROM contrato
WHERE certidao + cadastro + aditivo + prazo > 0
ORDER BY prioridade, saldo DESC;
