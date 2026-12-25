"""
Gera os gráficos do README (pasta imagens/).

Como rodar, depois de montar_sqlite.py:
    python scripts/gerar_graficos.py
"""

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.ticker import FuncFormatter

from analise import RAIZ, carregar, contratos_ativos, pagamentos_avaliados

IMAGENS = RAIZ / "imagens"
IMAGENS.mkdir(exist_ok=True)
# Mesmas cores do painel: cobre para o alerta, cinza-aço para o restante
COBRE, COBRE_CLARO, ACO, CINZA, TEXTO, APOIO = "#B5602F", "#E9C3A8", "#5E7282", "#8A98A3", "#1F2428", "#59636C"
MESES = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]

plt.rcParams.update({
    "font.size": 11, "text.color": TEXTO, "axes.labelcolor": APOIO, "xtick.color": APOIO, "ytick.color": APOIO,
    "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": "#C3CBD1",
    "axes.grid": True, "grid.color": "#ECEDEE", "axes.axisbelow": True,
})
pct = FuncFormatter(lambda x, _: f"{x:.0f}%")


def br(valor, casas=1):
    return f"{valor:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def salvar(fig, titulo, nome):
    fig.suptitle(titulo, x=0.02, ha="left", fontsize=14, fontweight="bold")
    fig.savefig(IMAGENS / nome, dpi=150)
    plt.close(fig)


base = carregar()
contratos = contratos_ativos(base)
pagamentos = pagamentos_avaliados(base)

# 1. Pendências por tipo
nomes = {"p_certidao": "Certidão vencida ou ausente", "p_prazo": "Prazo vencido, contrato ativo",
         "p_aditivo": "Aditivos acima de 25%", "p_cadastro": "Fornecedor com cadastro irregular"}
qtd = contratos[list(nomes)].sum().sort_values()
fig, ax = plt.subplots(figsize=(9, 3.8), layout="constrained")
barras = ax.barh([nomes[i] for i in qtd.index], qtd, color=[ACO] * (len(qtd) - 1) + [COBRE], height=0.6)
valores = [contratos.loc[contratos[i], "valor_atual"].sum() / 1e6 for i in qtd.index]
ax.bar_label(barras, [f"{n:.0f} contratos, R$ {br(v)} mi" for n, v in zip(qtd, valores)], padding=5)
ax.set_xlim(0, 23)
ax.grid(axis="y", visible=False)
ax.set_xlabel("Contratos ativos em 30/11/2026 (um contrato pode ter mais de uma pendência)")
com = (contratos["pendencias"] > 0).sum()
salvar(fig, f"{com} dos {len(contratos)} contratos ativos têm alguma pendência", "01-pendencias-por-tipo.png")

# 2. Taxa de conferência por mês e UF
p = pagamentos[pagamentos["data_pagamento"] >= "2025-07-01"].copy()
p["mes"] = p["data_pagamento"].dt.to_period("M")
taxa = 100 * p.pivot_table(index="mes", columns="uf", values="conferido", aggfunc="mean")
fig, ax = plt.subplots(figsize=(9, 4.3), layout="constrained")
x = [f"{MESES[m.month - 1]}\n{m.year}" if m.month in (1, 7) else MESES[m.month - 1] for m in taxa.index]
for uf, cor in [("GO", CINZA), ("DF", COBRE)]:
    ax.plot(range(len(x)), taxa[uf], color=cor, lw=2, marker="o", ms=6)
    ax.annotate(f"Obras {uf}\n{br(taxa[uf].iloc[-1], 0)}%", (len(x) - 1, taxa[uf].iloc[-1]), xytext=(12, 0), textcoords="offset points", va="center")
ax.axvline(8.5, color=APOIO, lw=1, ls=":")
ax.set_xticks(range(len(x)), x)
ax.set_ylim(0, 105)
ax.set_xlim(-0.3, len(x) + 1)
ax.yaxis.set_major_formatter(pct)
ax.set_ylabel("Pagamentos com conferência documental")
salvar(fig, "A conferência antes do pagamento caiu nas obras do DF em abril de 2026", "02-conferencia-por-mes.png")

# 3. Irregularidade com e sem conferência no DF, desde abril
d = pagamentos[(pagamentos["uf"] == "DF") & (pagamentos["data_pagamento"] >= "2026-04-01")]
g = 100 * d.groupby("conferido")["irregular"].mean()
n = d.groupby("conferido").size()
fig, ax = plt.subplots(figsize=(9, 3), layout="constrained")
barras = ax.barh([f"Com conferência\n({n[True]} pagamentos)", f"Sem conferência\n({n[False]} pagamentos)"], [g[True], g[False]], color=[ACO, COBRE], height=0.55)
ax.bar_label(barras, [f"{br(v)}%" for v in (g[True], g[False])], padding=5)
ax.set_xlim(0, 24)
ax.xaxis.set_major_formatter(pct)
ax.grid(axis="y", visible=False)
ax.set_xlabel("Pagamentos feitos com alguma certidão vencida ou ausente, DF, abr a nov/2026")
salvar(fig, "Sem conferência, 1 em cada 5 pagamentos do DF saiu irregular", "03-efeito-da-conferencia.png")

# 4. Aditivos: maior aditivo individual x soma
a = base["aditivos"].merge(base["contratos"][["cod_contrato", "valor_original"]], on="cod_contrato")
a["pct"] = 100 * a["valor_acrescimo"] / a["valor_original"]
s = a.groupby("cod_contrato")["pct"].agg(["max", "sum"]).query("sum > 25").sort_values("sum")
fig, ax = plt.subplots(figsize=(9, 5.6), layout="constrained")
ax.barh(s.index, s["sum"], color=COBRE_CLARO, height=0.65, label="Soma dos aditivos")
ax.barh(s.index, s["max"], color=COBRE, height=0.65, label="Maior aditivo individual")
ax.axvline(25, color=TEXTO, lw=1.5, ls="--")
ax.text(25.6, -0.9, "Limite de 25%", color=TEXTO, va="center")
ax.set_ylim(-1.4, len(s) - 0.4)
ax.legend(frameon=False, loc="lower right")
ax.grid(axis="y", visible=False)
ax.xaxis.set_major_formatter(pct)
ax.set_xlabel("Acréscimo sobre o valor original do contrato")
salvar(fig, f"{len(s)} contratos passaram do limite, e nenhum aditivo passou sozinho", "04-aditivos.png")
print(f"Gráficos salvos em {IMAGENS}")
