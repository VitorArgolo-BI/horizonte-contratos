"""
Gera a base fictícia do projeto: Construtora Horizonte Planalto.

Cria 6 arquivos CSV (separador ";" e decimal ",", padrão brasileiro) em
dados/brutos: obras, fornecedores, contratos, aditivos, certidoes e pagamentos.

A base simula a exportação de um sistema de suprimentos em 30/11/2026. Traz
certidões renovadas com atraso, aditivos sucessivos, contratos vencidos que
continuam ativos e também os problemas de qualidade tratados na limpeza.

Como rodar, dentro da pasta do projeto:
    pip install -r requirements.txt
    python scripts/gerar_dados.py

A semente aleatória é fixa (SEED), então o resultado é sempre o mesmo.
"""

from pathlib import Path

import numpy as np
import pandas as pd

SEED = 42
rng = np.random.default_rng(SEED)
DATA_BASE = pd.Timestamp("2026-11-30")
MUDANCA_DF = pd.Timestamp("2026-04-01")  # a conferência documental perde força nas obras do DF

PASTA_SAIDA = Path(__file__).resolve().parent.parent / "dados" / "brutos"
PASTA_SAIDA.mkdir(parents=True, exist_ok=True)


def dias(n):
    return pd.Timedelta(days=int(n))


def cnpj_valido(base12: str) -> str:
    """Calcula os 2 dígitos verificadores e devolve o CNPJ formatado."""

    def digito(numeros, pesos):
        resto = sum(int(n) * p for n, p in zip(numeros, pesos)) % 11
        return "0" if resto < 2 else str(11 - resto)

    p1 = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    d1 = digito(base12, p1)
    d2 = digito(base12 + d1, [6] + p1)
    s = base12 + d1 + d2
    return f"{s[:2]}.{s[2:5]}.{s[5:8]}/{s[8:12]}-{s[12:]}"


# ---------------------------------------------------------------------------
# Obras
# ---------------------------------------------------------------------------
obras = pd.DataFrame(
    [
        ("OB01", "Residencial Jardim das Araras", "Goiânia", "GO", "2024-01-15"),
        ("OB02", "Galpão Logístico Anápolis", "Anápolis", "GO", "2024-03-04"),
        ("OB03", "Condomínio Parque dos Buritis", "Aparecida de Goiânia", "GO", "2024-06-03"),
        ("OB04", "Centro Empresarial Ipê Branco", "Goiânia", "GO", "2024-09-02"),
        ("OB05", "Residencial Águas do Cerrado", "Caldas Novas", "GO", "2025-02-03"),
        ("OB06", "Edifício Candeeiro", "Brasília", "DF", "2024-08-05"),
        ("OB07", "Residencial Flor de Pequi", "Brasília", "DF", "2025-01-13"),
        ("OB08", "Centro Logístico Samambaia", "Brasília", "DF", "2025-05-05"),
    ],
    columns=["cod_obra", "nome_obra", "cidade", "uf", "data_inicio"],
)

# ---------------------------------------------------------------------------
# Fornecedores
# ---------------------------------------------------------------------------
# categoria: (termo no nome, valor mínimo, valor máximo do contrato, objeto)
CATEGORIAS = {
    "Fundações e estrutura": ("Fundações", 500_000, 2_600_000, "Execução de fundações e estrutura"),
    "Alvenaria e revestimento": ("Alvenaria", 200_000, 1_100_000, "Alvenaria, reboco e revestimento"),
    "Instalações elétricas": ("Elétrica", 180_000, 900_000, "Instalações elétricas"),
    "Instalações hidráulicas": ("Hidráulica", 150_000, 800_000, "Instalações hidrossanitárias"),
    "Locação de equipamentos": ("Locações", 60_000, 420_000, "Locação de equipamentos"),
    "Concreto e aço": ("Concreto", 300_000, 1_600_000, "Fornecimento de concreto e aço"),
    "Serviços técnicos": ("Engenharia", 40_000, 260_000, "Projetos, ensaios e laudos"),
}
NOMES = ["Pirapitinga", "Mutamba", "Jatobazal", "Lobeira", "Aroeirinha", "Sucupiral", "Guarirobal", "Mangabeiral",
         "Cagaiteira", "Baruzeiro", "Veredal", "Capim Dourado", "Pedra Canga", "Ribeirão Fundo", "Chapada Alta",
         "Murici", "Tamboril", "Angical"]
SUFIXOS = {"Fundações e estrutura": "Ltda", "Alvenaria e revestimento": "Ltda", "Instalações elétricas": "Ltda",
           "Instalações hidráulicas": "Ltda", "Locação de equipamentos": "Ltda", "Concreto e aço": "S.A.",
           "Serviços técnicos": "Ltda"}

linhas = []
for categoria, (termo, *_) in CATEGORIAS.items():
    for i, nome in enumerate(rng.choice(NOMES, 14, replace=False)):
        uf = "DF" if i >= 9 else "GO"
        cidade = "Brasília" if uf == "DF" else rng.choice(["Goiânia", "Aparecida de Goiânia", "Anápolis"], p=[0.6, 0.25, 0.15])
        linhas.append([f"{nome} {termo} {SUFIXOS[categoria]}", categoria, cidade, uf])
fornecedores = pd.DataFrame(linhas, columns=["razao_social", "categoria", "cidade", "uf"])
fornecedores = fornecedores.sample(frac=1, random_state=SEED).reset_index(drop=True)
fornecedores.insert(0, "cod_fornecedor", [f"F{i:03d}" for i in range(1, len(fornecedores) + 1)])
fornecedores["cnpj"] = [cnpj_valido(f"{n:08d}0001") for n in rng.choice(np.arange(1_000_000, 60_000_000), len(fornecedores), replace=False)]
fornecedores["situacao_cadastral"] = "Ativa"
fornecedores["desleixo"] = rng.choice([0.04, 0.45], len(fornecedores), p=[0.60, 0.40])

# ---------------------------------------------------------------------------
# Contratos
# ---------------------------------------------------------------------------
QTD_POR_OBRA = {"OB01": 34, "OB02": 28, "OB03": 34, "OB04": 32, "OB05": 26, "OB06": 32, "OB07": 30, "OB08": 24}
contratos = []
for obra in obras.itertuples():
    for _ in range(QTD_POR_OBRA[obra.cod_obra]):
        # A obra contrata quase sempre fornecedores da própria região
        uf = obra.uf if rng.random() < 0.92 else ("GO" if obra.uf == "DF" else "DF")
        f = fornecedores[fornecedores["uf"] == uf].sample(1, random_state=int(rng.integers(1e9))).iloc[0]
        _, minimo, maximo, objeto = CATEGORIAS[f["categoria"]]
        inicio_obra = pd.Timestamp(obra.data_inicio)
        assinatura = inicio_obra + dias(rng.integers(0, max(60, min(820, (DATA_BASE - inicio_obra).days - 60))))
        inicio = assinatura + dias(rng.integers(3, 20))
        fim = inicio + dias(30 * rng.integers(6, 21))
        valor = round(float(np.exp(rng.uniform(np.log(minimo), np.log(maximo)))), -2)
        contratos.append([f["cod_fornecedor"], obra.cod_obra, objeto, assinatura, inicio, fim, valor])
contratos = pd.DataFrame(contratos, columns=["cod_fornecedor", "cod_obra", "objeto", "data_assinatura", "data_inicio", "data_fim_original", "valor_original"])
contratos = contratos.sort_values("data_assinatura", ignore_index=True)
contratos.insert(0, "cod_contrato", [f"CT-{d.year}-{i:03d}" for i, d in enumerate(contratos["data_assinatura"], 1)])
uf_obra = obras.set_index("cod_obra")["uf"]

# ---------------------------------------------------------------------------
# Aditivos: cada um parece pequeno, mas a soma pode passar do limite de 25%
# ---------------------------------------------------------------------------
aditivos, fim_atual, valor_atual, vencido_ativo = [], {}, {}, set()
for c in contratos.itertuples():
    fim, valor = c.data_fim_original, c.valor_original
    descontrolado = rng.random() < (0.30 if uf_obra[c.cod_obra] == "DF" else 0.12)
    qtd = int(rng.integers(3, 6)) if descontrolado else int(rng.choice([0, 1, 2], p=[0.60, 0.28, 0.12]))
    data = c.data_inicio
    for n in range(1, qtd + 1):
        tipo = rng.choice(["Prazo", "Valor", "Prazo e valor"], p=[0.0, 0.55, 0.45] if descontrolado else [0.5, 0.2, 0.3])
        if tipo == "Valor":
            data = data + dias(rng.integers(35, 95))
        else:
            # Aditivo de prazo sai perto do fim; parte é assinada depois do vencimento
            data = max(data + dias(20), fim + dias(rng.integers(5, 40) if rng.random() < 0.17 else -rng.integers(3, 30)))
        if data > DATA_BASE:
            break
        acrescimo = round(c.valor_original * rng.uniform(0.07, 0.15) if descontrolado else c.valor_original * rng.uniform(0.03, 0.12), 2) if tipo != "Prazo" else 0.0
        novo_fim = fim + dias(30 * rng.integers(2, 6)) if tipo != "Valor" else pd.NaT
        aprovador = rng.choice(["Diretoria de Engenharia", "Gerência de Suprimentos"]) if rng.random() > (0.30 if descontrolado else 0.10) else None
        aditivos.append([c.cod_contrato, n, tipo, data, acrescimo, novo_fim, aprovador])
        fim, valor = (novo_fim if tipo != "Valor" else fim), valor + acrescimo
    fim_atual[c.cod_contrato], valor_atual[c.cod_contrato] = fim, valor
    if fim < DATA_BASE and (DATA_BASE - fim).days < 170 and rng.random() < 0.28:
        vencido_ativo.add(c.cod_contrato)
aditivos = pd.DataFrame(aditivos, columns=["cod_contrato", "numero_aditivo", "tipo_aditivo", "data_assinatura", "valor_acrescimo", "nova_data_fim", "aprovador"])
contratos["status"] = ["Ativo" if fim_atual[c] >= DATA_BASE or c in vencido_ativo else "Encerrado" for c in contratos["cod_contrato"]]

# ---------------------------------------------------------------------------
# Pagamentos mensais das medições
# ---------------------------------------------------------------------------
pagamentos = []
for c in contratos.itertuples():
    fim = fim_atual[c.cod_contrato]
    limite = DATA_BASE if c.cod_contrato in vencido_ativo else min(fim, DATA_BASE)
    # Contrato vencido e ativo segue recebendo parcelas depois do fim, dentro do valor contratado
    parcelas = max(3, round((max(fim, limite) - c.data_inicio).days / 30))
    valor_parcela = valor_atual[c.cod_contrato] * (0.85 if c.cod_contrato in vencido_ativo else 0.97) / parcelas
    data = c.data_inicio + dias(rng.integers(25, 36))
    while data <= limite:
        taxa = 0.93 if uf_obra[c.cod_obra] == "GO" else (0.88 if data < MUDANCA_DF else 0.34)
        pagamentos.append([c.cod_contrato, c.cod_fornecedor, data, round(valor_parcela * rng.uniform(0.75, 1.2), 2), "Sim" if rng.random() < taxa else "Não"])
        data += dias(rng.integers(27, 34))
pagamentos = pd.DataFrame(pagamentos, columns=["cod_contrato", "cod_fornecedor", "data_pagamento", "valor_pago", "conferencia_documental"])

# ---------------------------------------------------------------------------
# Certidões: histórico de renovações por fornecedor e tipo
# ---------------------------------------------------------------------------
PRAZOS = {"CND Federal": 180, "CRF FGTS": 30, "CNDT Trabalhista": 180, "CND Estadual": 60, "CND Municipal": 90}
certidoes = []
ativos = set(contratos.loc[contratos["status"] == "Ativo", "cod_fornecedor"])
for f in fornecedores.itertuples():
    meus = contratos[contratos["cod_fornecedor"] == f.cod_fornecedor]
    if meus.empty:
        continue
    final = DATA_BASE if f.cod_fornecedor in ativos else max(fim_atual[c] for c in meus["cod_contrato"])
    conferidos = pagamentos[(pagamentos["cod_fornecedor"] == f.cod_fornecedor) & (pagamentos["conferencia_documental"] == "Sim")]["data_pagamento"].sort_values()
    for tipo, prazo in PRAZOS.items():
        if tipo == "CND Municipal" and rng.random() < 0.03:
            continue  # certidão nunca entregue
        emissao = meus["data_assinatura"].min() - dias(rng.integers(1, 15))
        while emissao <= final:
            validade = emissao + dias(prazo)
            certidoes.append([f.cod_fornecedor, tipo, emissao, validade])
            proxima = validade - dias(rng.integers(0, 6))
            if rng.random() < f.desleixo:
                proxima = validade + dias(rng.integers(8, 75))
                # Quando o pagamento é conferido, a certidão vencida costuma ser cobrada antes de pagar
                cobrancas = conferidos[(conferidos > validade) & (conferidos <= proxima)]
                if len(cobrancas) and rng.random() < 0.95:
                    proxima = max(validade + dias(1), cobrancas.iloc[0] - dias(rng.integers(0, 3)))
            emissao = proxima
certidoes = pd.DataFrame(certidoes, columns=["cod_fornecedor", "tipo_certidao", "data_emissao", "data_validade"])

# Situação cadastral irregular em fornecedores com contrato ativo
for cod, situacao in zip(rng.choice(sorted(ativos), 4, replace=False), ["Inapta", "Suspensa", "Baixada", "Inapta"]):
    fornecedores.loc[fornecedores["cod_fornecedor"] == cod, "situacao_cadastral"] = situacao

# ---------------------------------------------------------------------------
# PROBLEMAS DE QUALIDADE: o que a limpeza precisa tratar
# ---------------------------------------------------------------------------
# 1) Cinco fornecedores cadastrados duas vezes, com códigos diferentes e o mesmo CNPJ
duplicaveis = [c for c in sorted(ativos) if (contratos["cod_fornecedor"] == c).sum() >= 2]
novos = []
for i, cod in enumerate(rng.choice(duplicaveis, 5, replace=False), len(fornecedores) + 1):
    copia = fornecedores[fornecedores["cod_fornecedor"] == cod].iloc[0].copy()
    novo = f"F{i:03d}"
    copia["cod_fornecedor"], copia["razao_social"] = novo, copia["razao_social"].upper()
    novos.append(copia)
    ultimo = contratos[contratos["cod_fornecedor"] == cod]["cod_contrato"].iloc[-1]
    contratos.loc[contratos["cod_contrato"] == ultimo, "cod_fornecedor"] = novo
fornecedores = pd.concat([fornecedores, pd.DataFrame(novos)], ignore_index=True).drop(columns="desleixo")

certidoes = certidoes.sort_values(["data_emissao", "cod_fornecedor", "tipo_certidao"], ignore_index=True)
certidoes.insert(0, "id_certidao", range(1, len(certidoes) + 1))
pagamentos = pagamentos.drop(columns="cod_fornecedor").sort_values(["data_pagamento", "cod_contrato"], ignore_index=True)
pagamentos.insert(0, "id_pagamento", range(1, len(pagamentos) + 1))
aditivos.insert(0, "id_aditivo", range(1, len(aditivos) + 1))


def sortear(df, n):
    return rng.choice(df.index, n, replace=False)


def em_texto(serie):
    return serie.dt.strftime("%Y-%m-%d")


for df in (contratos, aditivos, certidoes, pagamentos):
    for col in df.select_dtypes("datetime").columns:
        df[col] = em_texto(df[col])

# 2) Datas de emissão e validade trocadas entre si, e validade em branco
troca = sortear(certidoes, 28)
certidoes.loc[troca[:12], ["data_emissao", "data_validade"]] = certidoes.loc[troca[:12], ["data_validade", "data_emissao"]].to_numpy()
certidoes.loc[troca[12:], "data_validade"] = None
# 3) Tipo de certidão escrito de formas diferentes
for tipo, variante in [("CRF FGTS", "crf fgts"), ("CRF FGTS", "FGTS"), ("CND Federal", "CND FEDERAL"), ("CNDT Trabalhista", "CNDT")]:
    certidoes.loc[sortear(certidoes[certidoes["tipo_certidao"] == tipo], 45), "tipo_certidao"] = variante
# 4) Datas de pagamento em dois formatos
idx = sortear(pagamentos, int(len(pagamentos) * 0.12))
pagamentos.loc[idx, "data_pagamento"] = pd.to_datetime(pagamentos.loc[idx, "data_pagamento"]).dt.strftime("%d/%m/%Y")
# 5) Código do contrato com espaço no fim ou em minúsculas
idx = sortear(pagamentos, 90)
pagamentos.loc[idx[:45], "cod_contrato"] += " "
pagamentos.loc[idx[45:], "cod_contrato"] = pagamentos.loc[idx[45:], "cod_contrato"].str.lower()
# 6) CNPJ sem pontuação e sem zero à esquerda (como se tivesse virado número no Excel)
idx = sortear(fornecedores, 22)
fornecedores.loc[idx, "cnpj"] = fornecedores.loc[idx, "cnpj"].str.replace(r"\D", "", regex=True).astype("int64").astype(str)
# 7) Valores gravados como texto, com "R$" e ponto de milhar
pagamentos["valor_pago"] = pagamentos["valor_pago"].map(lambda v: f"{v:.2f}".replace(".", ","))
idx = sortear(pagamentos, 70)
pagamentos.loc[idx, "valor_pago"] = pagamentos.loc[idx, "valor_pago"].map(
    lambda v: "R$ " + f"{float(v.replace(',', '.')):,.2f}".replace(",", "X").replace(".", ",").replace("X", "."))
# 8) Linhas repetidas na exportação
certidoes = pd.concat([certidoes, certidoes.loc[sortear(certidoes, 60)]]).sort_values("id_certidao", kind="stable")
pagamentos = pd.concat([pagamentos, pagamentos.loc[sortear(pagamentos, 40)]]).sort_values("id_pagamento", kind="stable")

fornecedores = fornecedores[["cod_fornecedor", "razao_social", "cnpj", "categoria", "cidade", "uf", "situacao_cadastral"]]
for nome, df in {"obras": obras, "fornecedores": fornecedores, "contratos": contratos, "aditivos": aditivos,
                 "certidoes": certidoes, "pagamentos": pagamentos}.items():
    df.to_csv(PASTA_SAIDA / f"{nome}.csv", sep=";", decimal=",", index=False, encoding="utf-8-sig")
    print(f"{nome}.csv: {len(df):,} linhas")
