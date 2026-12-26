"""
Identidade visual da Horizonte Planalto nos gráficos do README.

Guarda as cores, as fontes e a moldura (marca, fundo e cartão branco) que o
painel usa. O script gerar_graficos.py chama quadro() para abrir a figura e salvar()
para gravar, e assim toda imagem do repositório sai com a mesma aparência.
"""

from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import FancyBboxPatch, Rectangle

PASTA = Path(__file__).resolve().parent
IMAGENS = PASTA.parent / "imagens"
IMAGENS.mkdir(exist_ok=True)

# Cobre para o alerta, cinza-aço para o restante
COBRE, COBRE_CLARO, ACO = "#B5602F", "#E9C3A8", "#5E7282"
GRAFITE, FUNDO, TEXTO, APOIO, BORDA, GRADE = "#24292E", "#ECEDEE", "#1F2428", "#59636C", "#DDE0E3", "#E8EAEC"

for arquivo in (PASTA / "marca").glob("*.ttf"):
    font_manager.fontManager.addfont(arquivo)
FONTE_TITULO = "Open Sans"

plt.rcParams.update({
    "font.family": "Open Sans", "font.size": 10.5, "text.color": TEXTO,
    "axes.labelcolor": APOIO, "xtick.color": APOIO, "ytick.color": APOIO, "xtick.major.size": 0, "ytick.major.size": 0,
    "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False, "axes.edgecolor": BORDA,
    "axes.grid": True, "grid.color": GRADE, "axes.axisbelow": True, "legend.frameon": False,
})


def br(valor, casas=1):
    """Número no padrão brasileiro: 1.234,5"""
    return f"{valor:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def retangulo(fundo, x, y, largura, altura, cor, **opcoes):
    fundo.add_patch(Rectangle((x, y), largura, altura, **{"facecolor": cor, "lw": 0, **opcoes}))


def cartao(fundo, x, y, largura, altura, raio):
    fundo.add_patch(FancyBboxPatch((x, y), largura, altura, boxstyle=f"round,pad=0,rounding_size={raio}",
                                   facecolor="white", edgecolor=BORDA, lw=0.8))


def marca(fundo, x, y, largura=40):
    fundo.imshow(plt.imread(PASTA / "marca" / "marca.png"), extent=(x, x + largura, y + largura * 0.75, y), aspect="auto", zorder=3)


def moldura(fundo, altura, titulo, subtitulo):
    """Desenha a parte fixa e devolve a área do gráfico: esquerda, topo, direita e base."""
    retangulo(fundo, 0, 0, 960, altura, FUNDO)
    retangulo(fundo, 0, 0, 960, 58, GRAFITE)
    for x, largura, topo in [(740, 40, 26), (782, 28, 8), (814, 44, 32), (862, 30, 6), (896, 46, 20)]:  # prédios ao fundo
        for y in range(topo, 58, 10):
            retangulo(fundo, x, y, largura / 2, min(10, 58 - y), "none", edgecolor="#3D454D", lw=0.7)
            retangulo(fundo, x + largura / 2, y, largura / 2, min(10, 58 - y), "none", edgecolor="#3D454D", lw=0.7)
    marca(fundo, 22, 12)
    fundo.text(74, 21, "Horizonte Planalto", color="white", fontsize=12.5, fontfamily=FONTE_TITULO, fontweight=600, va="center")
    fundo.text(74, 39, "Contratos e fornecedores", color="#B9C1C8", fontsize=8, va="center")
    fundo.text(22, 84, titulo, color=TEXTO, fontsize=16, fontfamily=FONTE_TITULO, fontweight=600, va="center")
    fundo.text(22, 108, subtitulo, color=APOIO, fontsize=10, va="center")
    cartao(fundo, 20, 128, 920, altura - 148, raio=0.1)
    return 36, 142, 926, altura - 32


def quadro(titulo, subtitulo, altura=5.4, colunas=1, **opcoes):
    """Abre uma figura de 960 pontos de largura já com a moldura da empresa."""
    fig, eixos = plt.subplots(1, colunas, figsize=(9.6, altura), layout="constrained", **opcoes)
    fundo = fig.add_axes((0, 0, 1, 1), zorder=-1)
    fundo.axis("off")
    pontos = altura * 100
    esquerda, topo, direita, base = moldura(fundo, pontos, titulo, subtitulo)
    fundo.set(xlim=(0, 960), ylim=(pontos, 0))
    fig.get_layout_engine().set(rect=(esquerda / 960, 1 - base / pontos, (direita - esquerda) / 960, (base - topo) / pontos))
    return fig, eixos


def salvar(fig, nome):
    fig.savefig(IMAGENS / nome, dpi=200)
    plt.close(fig)
