"""
Confere os números por dois caminhos (SQL e pandas) e gera docs/numeros_de_conferencia.md.

Se as consultas da pasta sql/ e a análise em pandas divergirem, o script para com erro.
O arquivo gerado serve para conferir as medidas do Power BI.

Como rodar, depois de montar_sqlite.py:
    python scripts/conferir_numeros.py
"""

import sqlite3

import pandas as pd

from analise import BANCO, RAIZ, carregar, contratos_ativos, exigencias, pagamentos_avaliados


def br(valor, casas=0):
    return f"{valor:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def sql(numero):
    arquivo = next((RAIZ / "sql").glob(f"{numero}_*.sql"))
    with sqlite3.connect(BANCO) as con:
        return pd.read_sql(arquivo.read_text(encoding="utf-8"), con)


def igual(nome, a, b, tolerancia=0.06):
    assert abs(a - b) <= tolerancia, f"{nome}: SQL {a} x pandas {b}"


b = carregar()
c, e, p = contratos_ativos(b), exigencias(b), pagamentos_avaliados(b)
par = b["parametros"].iloc[0]

# 01: panorama
q = sql("01").set_index("situacao")
marcas = {"Contratos ativos": c["pendencias"] >= 0, "Com alguma pendência": c["pendencias"] > 0, "Certidão vencida ou ausente": c["p_certidao"],
          "Aditivos acima do limite": c["p_aditivo"], "Prazo vencido e contrato ativo": c["p_prazo"], "Fornecedor com cadastro irregular": c["p_cadastro"]}
for nome, m in marcas.items():
    igual(nome, q.loc[nome, "contratos"], m.sum())
    igual(nome, q.loc[nome, "valor_atual"], c.loc[m, "valor_atual"].sum())
# 02: certidões
q2 = sql("02").set_index("tipo_certidao")
for coluna, situacao in [("vencidas", "Vencida"), ("ausentes", "Ausente"), ("vencem_em_15_dias", "Vence em 15 dias")]:
    for tipo in q2.index:
        igual(f"{tipo} {situacao}", q2.loc[tipo, coluna], ((e["tipo_certidao"] == tipo) & (e["situacao"] == situacao)).sum())
# 03 e 04: pagamentos irregulares e conferência
p["ano"] = p["data_pagamento"].dt.strftime("%Y")
p["periodo"] = (p["data_pagamento"] >= "2026-04-01").map({False: "1. Até mar/2026", True: "2. Desde abr/2026"})
for r in sql("03").itertuples():
    g = p[(p["ano"] == r.ano) & (p["uf"] == r.uf)]
    igual("total pago", r.total_pago, g["valor_pago"].sum())
    igual("pago irregular", r.pago_irregular, g["pago_irregular"].sum())
q4 = sql("04")
for r in q4.itertuples():
    g = p[(p["periodo"] == r.periodo) & (p["uf"] == r.uf)]
    igual("conferidos", r.conferidos_pct, 100 * g["conferido"].mean())
    igual("irregulares sem conferência", r.irregulares_sem_conferencia_pct, 100 * g.loc[~g["conferido"], "irregular"].mean())
    igual("irregulares com conferência", r.irregulares_com_conferencia_pct, 100 * g.loc[g["conferido"], "irregular"].mean())
# 05: aditivos acima do limite, em todos os contratos
soma = b["aditivos"].groupby("cod_contrato")["valor_acrescimo"].sum()
original = b["contratos"].set_index("cod_contrato")["valor_original"]
acima = soma[soma > original.reindex(soma.index) * par["limite_aditivo"]]
q5 = sql("05")
assert set(q5["cod_contrato"]) == set(acima.index), "consulta 05 diverge do pandas"
# 06: falhas nos aditivos
a = b["aditivos"].merge(b["contratos"][["cod_contrato", "cod_obra", "data_fim_original"]], on="cod_contrato").merge(b["obras"][["cod_obra", "uf"]], on="cod_obra")
a = a.sort_values(["cod_contrato", "numero_aditivo"])
a["fim_anterior"] = a.groupby("cod_contrato")["nova_data_fim"].transform(lambda s: s.shift().ffill()).fillna(a["data_fim_original"])
a["atrasado"], a["sem_aprovador"] = a["data_assinatura"] > a["fim_anterior"], a["aprovador"] == "Não informado"
q6 = sql("06")
for r in q6.itertuples():
    g = a[a["uf"] == r.uf]
    igual("sem aprovador", r.sem_aprovador, g["sem_aprovador"].sum())
    igual("após vencimento", r.assinados_apos_vencimento, g["atrasado"].sum())
# 07: pagamentos após o fim
v = p.merge(c.loc[c["p_prazo"], ["cod_contrato", "fim_atual"]], on="cod_contrato")
apos = v.loc[v["data_pagamento"] > v["fim_atual"], "valor_pago"]
q7 = sql("07")
igual("valor após o fim", q7["valor_apos_o_fim"].sum(), apos.sum())
# 08: fila de prioridade
q8 = sql("08")
for nivel in ("Alta", "Média"):
    assert set(q8.loc[q8["prioridade"] == nivel, "cod_contrato"]) == set(c.loc[c["prioridade"] == nivel, "cod_contrato"]), nivel
igual("saldo da fila", q8["saldo"].sum(), c.loc[c["pendencias"] > 0, "saldo"].sum(), 0.5)

t = ["# Números de conferência", "",
     "Calculados sobre `dados/horizonte_planalto.db`, com data-base em 30/11/2026. As consultas SQL e a análise em pandas chegaram aos mesmos valores. "
     "Compare com as medidas do Power BI, usando os mesmos filtros.", "",
     "## Contratos ativos", "", "| Situação | Contratos | Valor Atual (R$) |", "| --- | ---: | ---: |"]
t += [f"| {n} | {m.sum()} | {br(c.loc[m, 'valor_atual'].sum())} |" for n, m in marcas.items()]
t += ["", "## Contratos ativos por obra", "", "| Obra | Contratos | Com pendência | Prioridade alta |", "| --- | ---: | ---: | ---: |"]
t += [f"| {o} | {len(g)} | {(g['pendencias'] > 0).sum()} | {(g['prioridade'] == 'Alta').sum()} |" for o, g in c.groupby("nome_obra")]
t += ["", "## Certidões exigidas dos fornecedores com contrato ativo", "", "| Tipo | Exigidas | Vencidas | Ausentes | Vencem em 15 dias |", "| --- | ---: | ---: | ---: | ---: |"]
t += [f"| {r.Index} | {r.exigidas} | {r.vencidas} | {r.ausentes} | {r.vencem_em_15_dias} |" for r in q2.itertuples()]
t += ["", "## Pagamentos", "", "| UF | Período | Pago (R$) | Pago Irregular (R$) | % Pago Irregular | % Conferido |", "| --- | --- | ---: | ---: | ---: | ---: |"]
for (uf, per), g in p.groupby(["uf", "periodo"]):
    t.append(f"| {uf} | {per[3:]} | {br(g['valor_pago'].sum())} | {br(g['pago_irregular'].sum())} | {br(100 * g['pago_irregular'].sum() / g['valor_pago'].sum(), 1)} | {br(100 * g['conferido'].mean(), 1)} |")
t.append(f"| Total | Todo o período | {br(p['valor_pago'].sum())} | {br(p['pago_irregular'].sum())} | {br(100 * p['pago_irregular'].sum() / p['valor_pago'].sum(), 1)} | {br(100 * p['conferido'].mean(), 1)} |")
t += ["", "## Aditivos", "", "| Indicador | Valor |", "| --- | ---: |",
      f"| Aditivos | {len(a)} |", f"| Valor acrescido (R$) | {br(a['valor_acrescimo'].sum())} |", f"| Contratos acima do limite, ativos e encerrados | {len(acima)} |",
      f"| Valor acima do limite (R$) | {br(q5['valor_acima_do_limite'].sum())} |", f"| Aditivos sem aprovador | {a['sem_aprovador'].sum()} |",
      f"| Aditivos assinados após o vencimento | {a['atrasado'].sum()} |", f"| Pago após o fim do contrato (R$) | {br(apos.sum())} |", ""]
destino = RAIZ / "docs" / "numeros_de_conferencia.md"
destino.parent.mkdir(exist_ok=True)
destino.write_text("\n".join(t), encoding="utf-8")
print(f"SQL e pandas conferem. Relatório salvo em {destino}")
