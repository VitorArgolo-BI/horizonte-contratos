"""
Limpa os dados brutos e monta o banco SQLite usado nas consultas SQL.

As regras são as mesmas aplicadas no Power Query do relatório, para que os
números do SQL e do Power BI possam ser comparados.

Como rodar, depois de gerar_dados.py:
    python scripts/montar_sqlite.py
"""

import sqlite3
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent
BRUTOS = RAIZ / "dados" / "brutos"
DESTINO = RAIZ / "dados" / "horizonte_planalto.db"

# Data em que a base foi extraída. Fixa, para o resultado não mudar com o dia em que o projeto é aberto.
DATA_BASE = "2026-11-30"
LIMITE_ADITIVO = 0.25  # política interna: acréscimos somados de até 25% do valor original
TIPOS = pd.DataFrame(
    [("CND Federal", 180), ("CRF FGTS", 30), ("CNDT Trabalhista", 180), ("CND Estadual", 60), ("CND Municipal", 90)],
    columns=["tipo_certidao", "prazo_dias"],
)


def ler(nome):
    return pd.read_csv(BRUTOS / f"{nome}.csv", sep=";", dtype=str, encoding="utf-8-sig")


def numero(serie):
    """Converte '1.234,56' ou 'R$ 1.234,56' em número."""
    texto = serie.str.replace("R$ ", "", regex=False).str.replace(".", "", regex=False)
    return pd.to_numeric(texto.str.replace(",", ".", regex=False))


# Fornecedores
f = ler("fornecedores")
# CNPJ que perdeu pontuação e zeros à esquerda volta a ter 14 dígitos
d = f["cnpj"].str.replace(r"\D", "", regex=True).str.zfill(14)
f["cnpj"] = d.str[:2] + "." + d.str[2:5] + "." + d.str[5:8] + "/" + d.str[8:12] + "-" + d.str[12:]
# O mesmo CNPJ com dois códigos é um fornecedor só: vale o código mais antigo (o menor).
# Sem isso, o contrato ligado ao código novo parece não ter nenhuma certidão.
f = f.sort_values("cod_fornecedor")
codigo_principal = f.set_index("cod_fornecedor")["cnpj"].map(f.drop_duplicates("cnpj").set_index("cnpj")["cod_fornecedor"])
f = f.drop_duplicates("cnpj")

# Contratos e aditivos
c = ler("contratos")
c["cod_fornecedor"] = c["cod_fornecedor"].map(codigo_principal)
c["valor_original"] = pd.to_numeric(c["valor_original"].str.replace(",", ".", regex=False))
a = ler("aditivos")
a["valor_acrescimo"] = pd.to_numeric(a["valor_acrescimo"].str.replace(",", ".", regex=False))
a["numero_aditivo"] = a["numero_aditivo"].astype(int)
# Aprovador em branco é uma falha de controle, então fica visível em vez de sumir
a["aprovador"] = a["aprovador"].fillna("Não informado")

# Certidões
ce = ler("certidoes").drop_duplicates()
ce["tipo_certidao"] = ce["tipo_certidao"].replace(
    {"crf fgts": "CRF FGTS", "FGTS": "CRF FGTS", "CND FEDERAL": "CND Federal", "CNDT": "CNDT Trabalhista"})
# Validade em branco: emissão + prazo do tipo
prazo = pd.to_timedelta(ce["tipo_certidao"].map(TIPOS.set_index("tipo_certidao")["prazo_dias"]), unit="D")
calculada = (pd.to_datetime(ce["data_emissao"]) + prazo).dt.strftime("%Y-%m-%d")
ce["data_validade"] = ce["data_validade"].fillna(calculada)
# Validade anterior à emissão: as datas foram digitadas nos campos trocados.
# A diferença entre elas é exatamente o prazo do tipo, o que confirma a troca.
trocada = ce["data_validade"] < ce["data_emissao"]
ce.loc[trocada, ["data_emissao", "data_validade"]] = ce.loc[trocada, ["data_validade", "data_emissao"]].to_numpy()
ce["id_certidao"] = ce["id_certidao"].astype(int)

# Pagamentos
p = ler("pagamentos").drop_duplicates()
p["id_pagamento"] = p["id_pagamento"].astype(int)
p["cod_contrato"] = p["cod_contrato"].str.strip().str.upper()
brasileira = p["data_pagamento"].str.contains("/")
p.loc[brasileira, "data_pagamento"] = pd.to_datetime(p.loc[brasileira, "data_pagamento"], format="%d/%m/%Y").dt.strftime("%Y-%m-%d")
p["valor_pago"] = numero(p["valor_pago"])

DESTINO.unlink(missing_ok=True)
with sqlite3.connect(DESTINO) as con:
    for nome, df in {"obras": ler("obras"), "fornecedores": f, "contratos": c, "aditivos": a, "certidoes": ce,
                     "pagamentos": p, "tipos_certidao": TIPOS,
                     "parametros": pd.DataFrame({"data_base": [DATA_BASE], "limite_aditivo": [LIMITE_ADITIVO]})}.items():
        df.to_sql(nome, con, index=False)
    con.execute("CREATE INDEX ix_certidoes ON certidoes (cod_fornecedor, tipo_certidao, data_validade)")
    con.execute("CREATE INDEX ix_pagamentos ON pagamentos (cod_contrato, data_pagamento)")

print(f"Banco criado em {DESTINO}: {len(c)} contratos, {len(a)} aditivos, {len(ce)} certidões e {len(p)} pagamentos")
