"""
Gera excel/controle_documental.xlsx: a rotina de acompanhamento, com fórmulas.

Ao trocar a data-base na aba Parâmetros, os prazos, as situações e as prioridades
são recalculados pelo próprio Excel.

Como rodar, depois de montar_sqlite.py:
    python scripts/gerar_planilha_controle.py
"""

from openpyxl import Workbook
from openpyxl.formatting.rule import CellIsRule
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from analise import RAIZ, carregar, contratos_ativos, exigencias

base = carregar()
contratos = contratos_ativos(base).sort_values("cod_contrato")
certidoes = exigencias(base).merge(base["fornecedores"][["cod_fornecedor", "razao_social"]], on="cod_fornecedor").sort_values(
    ["razao_social", "cod_fornecedor", "tipo_certidao"])

CAB, ENTRADA = PatternFill("solid", fgColor="1F4E79"), PatternFill("solid", fgColor="FFF2CC")
CORES = {"Vencida": "F8CBAD", "Ausente": "F8CBAD", "Vence em breve": "FFE699", "Alta": "F8CBAD", "Média": "FFE699"}
DATA, REAL, PCT = "dd/mm/yyyy", '"R$" #,##0.00', "0.0%"
wb = Workbook()


def aba(titulo, cabecalho, larguras):
    ws = wb.create_sheet(titulo)
    ws.append(cabecalho)
    for i, largura in enumerate(larguras, 1):
        ws.column_dimensions[get_column_letter(i)].width = largura
        c = ws.cell(1, i)
        c.font, c.fill, c.alignment = Font(bold=True, color="FFFFFF"), CAB, Alignment(wrap_text=True, vertical="center")
    ws.row_dimensions[1].height = 32
    ws.freeze_panes = "B2"
    return ws


def destacar(ws, faixa, textos):
    for t in textos:
        ws.conditional_formatting.add(faixa, CellIsRule(operator="equal", formula=[f'"{t}"'], fill=PatternFill("solid", bgColor=CORES[t])))


def formatar(ws, formatos):
    for col, fmt in formatos.items():
        for celula in ws[col][1:]:
            celula.number_format = fmt


# Certidões
cert = aba("Certidões", ["Código", "Fornecedor", "Certidão", "Validade", "Dias para vencer", "Situação"], [10, 38, 20, 13, 12, 17])
for i, r in enumerate(certidoes.itertuples(), 2):
    cert.append([r.cod_fornecedor, r.razao_social, r.tipo_certidao, None if r.situacao == "Ausente" else r.data_validade.to_pydatetime(),
                 f'=IF(D{i}="","",D{i}-Resumo!$B$3)',
                 f'=IF(D{i}="","Ausente",IF(E{i}<0,"Vencida",IF(E{i}<=Resumo!$B$4,"Vence em breve","Válida")))'])
fim_cert = cert.max_row
formatar(cert, {"D": DATA, "E": "0"})
destacar(cert, f"F2:F{fim_cert}", ["Vencida", "Ausente", "Vence em breve"])
cert.auto_filter.ref = f"A1:F{fim_cert}"

# Contratos
ct = aba("Contratos", ["Contrato", "Código fornecedor", "Fornecedor", "Obra", "Valor original", "Aditivos de valor", "Valor atual", "Acréscimo",
                       "Fim atual", "Pago", "Saldo", "Situação cadastral", "Certidões pendentes", "Prazo vencido", "Acima do limite",
                       "Pendências", "Prioridade"],
         [13, 11, 34, 32, 17, 16, 17, 11, 12, 17, 17, 12, 11, 10, 10, 11, 11])
for i, r in enumerate(contratos.itertuples(), 2):
    ct.append([r.cod_contrato, r.cod_fornecedor, r.razao_social, r.nome_obra, r.valor_original, r.acrescimo, f"=E{i}+F{i}", f"=F{i}/E{i}",
               r.fim_atual.to_pydatetime(), r.valor_pago, f"=G{i}-J{i}", r.situacao_cadastral,
               f"=COUNTIFS('Certidões'!$A$2:$A${fim_cert},B{i},'Certidões'!$F$2:$F${fim_cert},\"Vencida\")"
               f"+COUNTIFS('Certidões'!$A$2:$A${fim_cert},B{i},'Certidões'!$F$2:$F${fim_cert},\"Ausente\")",
               f'=IF(I{i}<Resumo!$B$3,"Sim","Não")', f'=IF(H{i}>Resumo!$B$5,"Sim","Não")',
               f'=(M{i}>0)+(N{i}="Sim")+(O{i}="Sim")+(L{i}<>"Ativa")',
               f'=IF(OR(L{i}<>"Ativa",P{i}>=2),"Alta",IF(P{i}=1,"Média","Em dia"))'])
fim_ct = ct.max_row
formatar(ct, {"E": REAL, "F": REAL, "G": REAL, "H": PCT, "I": DATA, "J": REAL, "K": REAL})
destacar(ct, f"Q2:Q{fim_ct}", ["Alta", "Média"])
ct.auto_filter.ref = f"A1:Q{fim_ct}"

# Resumo e parâmetros
rs = wb["Sheet"]
rs.title = "Resumo"
rs.column_dimensions["A"].width, rs.column_dimensions["B"].width, rs.column_dimensions["C"].width = 42, 18, 60
negrito = Font(bold=True)
rs["A1"] = "Controle documental de fornecedores e contratos"
rs["A1"].font = Font(bold=True, size=14)
rs["C1"] = "Dados fictícios. Edite só as células amarelas."
for lin, (rotulo, valor, fmt, nota) in enumerate([
    ("Data-base", base["parametros"]["data_base"].iloc[0].to_pydatetime(), DATA, "Troque pela data de hoje quando usar com dados atualizados"),
    ("Avisar quantos dias antes de vencer", 15, "0", "O CRF do FGTS vale 30 dias: um aviso maior que 15 marcaria quase todos"),
    ("Limite de acréscimo por aditivos", 0.25, PCT, "Política interna fictícia"),
], 3):
    rs.cell(lin, 1, rotulo)
    rs.cell(lin, 3, nota).font = Font(color="5F5F5F")
    c = rs.cell(lin, 2, valor)
    c.number_format, c.fill = fmt, ENTRADA
Q = f"Contratos!$Q$2:$Q${fim_ct}"
G = f"Contratos!$G$2:$G${fim_ct}"
linhas = [
    ("Contratos ativos", f"=COUNTA(Contratos!$A$2:$A${fim_ct})", "0"),
    ("Contratos com pendência", f'=COUNTIF(Contratos!$P$2:$P${fim_ct},">0")', "0"),
    ("Percentual com pendência", "=B9/B8", PCT),
    ("Valor atual dos contratos com pendência", f'=SUMIF(Contratos!$P$2:$P${fim_ct},">0",{G})', REAL),
    ("Prioridade alta", f'=COUNTIF({Q},"Alta")', "0"),
    ("Prioridade média", f'=COUNTIF({Q},"Média")', "0"),
    ("Certidões vencidas", f"=COUNTIF('Certidões'!$F$2:$F${fim_cert},\"Vencida\")", "0"),
    ("Certidões ausentes", f"=COUNTIF('Certidões'!$F$2:$F${fim_cert},\"Ausente\")", "0"),
    ("Certidões que vencem em breve", f"=COUNTIF('Certidões'!$F$2:$F${fim_cert},\"Vence em breve\")", "0"),
]
rs["A7"] = "Indicadores"
rs["A7"].font = negrito
for lin, (rotulo, formula, fmt) in enumerate(linhas, 8):
    rs.cell(lin, 1, rotulo)
    c = rs.cell(lin, 2, formula)
    c.number_format, c.font = fmt, negrito

destino = RAIZ / "excel" / "controle_documental.xlsx"
destino.parent.mkdir(exist_ok=True)
wb.save(destino)
print(f"Planilha salva em {destino}")
