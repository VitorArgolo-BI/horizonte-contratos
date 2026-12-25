"""
Análise de conformidade em pandas, usada pelos gráficos, pela planilha e pela conferência.

Refaz por outro caminho as contas das consultas SQL. A pergunta central é sempre a
mesma: na data X, o fornecedor tinha os 5 tipos de certidão válidos?
"""

import sqlite3
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent
BANCO = RAIZ / "dados" / "horizonte_planalto.db"


def carregar():
    datas = {
        "obras": ["data_inicio"],
        "fornecedores": [],
        "contratos": ["data_assinatura", "data_inicio", "data_fim_original"],
        "aditivos": ["data_assinatura", "nova_data_fim"],
        "certidoes": ["data_emissao", "data_validade"],
        "pagamentos": ["data_pagamento"],
        "tipos_certidao": [],
        "parametros": ["data_base"],
    }
    with sqlite3.connect(BANCO) as con:
        return {t: pd.read_sql(f"SELECT * FROM {t}", con, parse_dates=cols) for t, cols in datas.items()}


def exigencias(b):
    """Uma linha por fornecedor com contrato ativo e tipo de certidão, com a situação na data-base."""
    data_base = b["parametros"]["data_base"].iloc[0]
    ativos = b["contratos"].query("status == 'Ativo'")[["cod_fornecedor"]].drop_duplicates()
    ultima = b["certidoes"].groupby(["cod_fornecedor", "tipo_certidao"], as_index=False)["data_validade"].max()
    e = ativos.merge(b["tipos_certidao"], how="cross").merge(ultima, how="left", on=["cod_fornecedor", "tipo_certidao"])
    e["dias"] = (e["data_validade"] - data_base).dt.days

    def situacao(dias):
        if pd.isna(dias):
            return "Ausente"
        return "Vencida" if dias < 0 else "Vence em 15 dias" if dias <= 15 else "Válida"

    e["situacao"] = e["dias"].map(situacao)
    e["pendente"] = e["situacao"].isin(["Vencida", "Ausente"])
    return e


def contratos_ativos(b):
    """Uma linha por contrato ativo, com as 4 verificações e a prioridade."""
    par = b["parametros"].iloc[0]
    c = b["contratos"].query("status == 'Ativo'").merge(b["fornecedores"].drop(columns=["uf", "cidade"]), on="cod_fornecedor").merge(
        b["obras"][["cod_obra", "nome_obra", "uf"]], on="cod_obra")
    ad = b["aditivos"].groupby("cod_contrato").agg(acrescimo=("valor_acrescimo", "sum"), novo_fim=("nova_data_fim", "max"))
    c = c.join(ad, on="cod_contrato").join(b["pagamentos"].groupby("cod_contrato")["valor_pago"].sum(), on="cod_contrato")
    c["acrescimo"], c["valor_pago"] = c["acrescimo"].fillna(0), c["valor_pago"].fillna(0)
    c["valor_atual"] = c["valor_original"] + c["acrescimo"]
    c["saldo"] = c["valor_atual"] - c["valor_pago"]
    c["fim_atual"] = c["novo_fim"].fillna(c["data_fim_original"])
    c["certidoes_pendentes"] = c["cod_fornecedor"].map(exigencias(b).groupby("cod_fornecedor")["pendente"].sum())
    c["p_certidao"] = c["certidoes_pendentes"] > 0
    c["p_aditivo"] = c["acrescimo"] / c["valor_original"] > par["limite_aditivo"]
    c["p_prazo"] = c["fim_atual"] < par["data_base"]
    c["p_cadastro"] = c["situacao_cadastral"] != "Ativa"
    c["pendencias"] = c[["p_certidao", "p_aditivo", "p_prazo", "p_cadastro"]].sum(axis=1)
    c["prioridade"] = "Em dia"
    c.loc[c["pendencias"] == 1, "prioridade"] = "Média"
    c.loc[(c["pendencias"] >= 2) | c["p_cadastro"], "prioridade"] = "Alta"
    return c


def pagamentos_avaliados(b):
    """Marca cada pagamento como irregular se faltava algum dos 5 tipos válidos naquele dia."""
    p = b["pagamentos"].merge(b["contratos"][["cod_contrato", "cod_fornecedor", "cod_obra"]], on="cod_contrato").merge(
        b["obras"][["cod_obra", "nome_obra", "uf"]], on="cod_obra")
    cruzado = p[["id_pagamento", "cod_fornecedor", "data_pagamento"]].merge(b["certidoes"], on="cod_fornecedor")
    validas = cruzado[cruzado["data_pagamento"].between(cruzado["data_emissao"], cruzado["data_validade"])]
    tipos_validos = validas.groupby("id_pagamento")["tipo_certidao"].nunique()
    p["irregular"] = p["id_pagamento"].map(tipos_validos).fillna(0) < len(b["tipos_certidao"])
    p["pago_irregular"] = p["valor_pago"] * p["irregular"]
    p["conferido"] = p["conferencia_documental"] == "Sim"
    return p
