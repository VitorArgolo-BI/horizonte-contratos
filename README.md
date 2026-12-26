# Conformidade documental de fornecedores e contratos

**43 dos 135 contratos ativos têm alguma pendência documental. Esta análise mostra quais são, onde o controle falhou e por onde começar a regularização.**

Análise de contratos de suprimentos da Construtora Horizonte Planalto, uma empresa fictícia de Goiânia com 8 obras em Goiás e no Distrito Federal: 240 contratos, 98 fornecedores, 4 mil certidões e R$ 99,5 milhões em pagamentos, de 2024 a novembro de 2026. Empresas, CNPJs e dados são fictícios, e qualquer semelhança é coincidência.

![Prévia da página Visão executiva do painel](imagens/painel-1-visao-executiva.png)

## O problema

A empresa exige 5 certidões de cada fornecedor (Federal, FGTS, Trabalhista, Estadual e Municipal), mas ninguém sabia dizer quantas estavam em dia. As perguntas foram:

1. Quantos contratos ativos têm pendência, e de que tipo?
2. Quais certidões estão vencidas, ausentes ou perto de vencer?
3. Quanto foi pago a fornecedores irregulares no dia do pagamento?
4. A conferência antes do pagamento funciona?
5. Quais aditivos fugiram do controle?
6. Quais contratos vencidos continuam recebendo?
7. Por onde começar?

## O que os dados mostram

| Contratos ativos em 30/11/2026 | Contratos | Valor atual |
| --- | ---: | ---: |
| Total | 135 | R$ 69,3 mi |
| **Com alguma pendência** | **43** | **R$ 26,6 mi** |
| Certidão vencida ou ausente | 17 | R$ 8,7 mi |
| Prazo vencido e contrato ativo | 13 | R$ 8,6 mi |
| Soma dos aditivos acima de 25% | 11 | R$ 7,8 mi |
| Fornecedor com cadastro irregular | 7 | R$ 4,6 mi |

Um contrato pode ter mais de uma pendência, por isso as linhas não somam 43.

![Contratos ativos por tipo de pendência](imagens/01-pendencias-por-tipo.png)

- **O controle enfraqueceu nas obras do DF.** Até março de 2026, 88% dos pagamentos passavam por conferência documental. Desde abril, são 33%. O valor pago a fornecedor irregular subiu de 3,3% para 9,4%, enquanto em Goiás caiu de 8,7% para 4,8%.
- **Sem conferência, 1 em cada 5 pagamentos saiu irregular.** No DF, desde abril, foram 19,8% dos pagamentos sem conferência, contra 1,2% dos conferidos.
- **R$ 7,1 milhões foram pagos com alguma certidão vencida ou ausente**, 7,2% do total do período.
- **Os aditivos passam do limite aos poucos.** Em 18 contratos, 11 deles ativos, a soma passou de 25% do valor original. Nenhum aditivo passou de 15% sozinho. Outros 34 aditivos não têm aprovador registrado.
- **R$ 1,4 milhão foi pago depois do fim do contrato**, em 13 contratos sem aditivo de prazo.

![Conferência documental por mês](imagens/02-conferencia-por-mes.png)

![Pagamentos irregulares com e sem conferência](imagens/03-efeito-da-conferencia.png)

![Soma dos aditivos por contrato](imagens/04-aditivos.png)

## O painel

O painel tem 4 páginas. A primeira, no início deste README, desenha cada obra como um prédio em que cada janela é um contrato ativo. As outras três:

![Prévia da página Certidões e pagamentos do painel](imagens/painel-2-certidoes-e-pagamentos.png)

![Prévia da página Aditivos e prazos do painel](imagens/painel-3-aditivos-e-prazos.png)

![Prévia da página Fila de prioridade do painel](imagens/painel-4-fila-de-prioridade.png)

As imagens do painel são prévias do layout, montadas com os números deste projeto. Não são capturas do Power BI Desktop, onde fontes e espaçamentos podem variar um pouco.

## Recomendações

| Ação | Alcance nos dados |
| --- | --- |
| Bloquear pagamento sem conferência, começando pelo DF | R$ 1,5 milhão saiu irregular e sem conferência no DF, de abril a novembro |
| Cobrar as certidões vencidas ou ausentes e avisar 15 dias antes do vencimento | 16 certidões de 14 fornecedores hoje, e outras 62 que vencem em 15 dias |
| Somar os aditivos anteriores antes de aprovar um novo | R$ 1,25 milhão acima do limite de 25% |
| Encerrar ou aditar os contratos vencidos antes da próxima medição | 13 contratos |
| Seguir a fila de prioridade | 11 contratos de prioridade alta, com R$ 3,1 milhões ainda a pagar |

Os valores mostram exposição a risco, e não economia: o serviço pode ter sido prestado corretamente. A diferença entre pagamentos com e sem conferência é uma associação nos dados, e não prova sozinha a causa.

## Como o projeto foi feito

1. **Limpeza (Power Query e Python):** 5 fornecedores cadastrados duas vezes com o mesmo CNPJ, 100 linhas repetidas, datas em dois formatos, datas de emissão e validade trocadas, validades em branco e valores gravados como texto.
2. **Consultas (SQL):** 8 perguntas de negócio em SQLite, com funções de data, CASE, subconsultas com EXISTS, CROSS JOIN, CTE e função de janela.
3. **Análise (Python):** a situação de cada fornecedor foi reconstruída no dia de cada pagamento. O script de conferência compara SQL e pandas e para se houver diferença.
4. **Rotina de controle (Excel):** planilha com fórmulas que recalcula prazos e prioridades quando a data-base muda.
5. **Modelo e painel (Power BI):** 4 tabelas de fatos e um quadro de exigências, ligados a dimensões compartilhadas, com 42 medidas DAX e 4 páginas.

### Regras adotadas

- **Data-base fixa em 30/11/2026**, para o resultado não mudar com o dia em que o projeto é aberto.
- **Fornecedor regular** é o que tem os 5 tipos de certidão válidos na data avaliada.
- **Prazos das certidões** foram simplificados: Federal e Trabalhista 180 dias, FGTS 30, Estadual 60 e Municipal 90. Na vida real, vale o prazo impresso no documento.
- **Limite de 25% em aditivos** é política interna da empresa fictícia, inspirada no artigo 125 da Lei 14.133/2021, que vale para contratos públicos.
- **Prioridade alta** é o fornecedor com cadastro irregular ou o contrato com duas pendências ou mais. Média é uma pendência.

As decisões de tratamento estão comentadas em [`scripts/montar_sqlite.py`](scripts/montar_sqlite.py) e nas etapas do Power Query.

Uso IA como apoio para trazer eficiência, conferência e automatização para as minhas atividades na construção do código e do painel.

## Estrutura

```text
dados/brutos/    6 CSVs como saíram do sistema, com os problemas de qualidade
dados/           banco SQLite já tratado
sql/             8 consultas, uma por pergunta de negócio
excel/           controle documental com fórmulas
powerbi/         projeto do Power BI (.pbip), com modelo e relatório em texto
scripts/         geração da base, limpeza, análise, planilha, gráficos, identidade visual e conferência
docs/            números de conferência entre SQL, Python e Power BI
imagens/         gráficos e prévias do painel usados neste README
```

## Como abrir o painel

1. Instale a versão atual do [Power BI Desktop](https://www.microsoft.com/pt-br/power-platform/products/power-bi/desktop).
2. Baixe o repositório em **Code > Download ZIP** e extraia em uma pasta de caminho curto, como `C:\Projetos`.
3. Abra `powerbi/HorizontePlanalto.pbip`. O painel abre sem dados: clique em **Atualizar** para carregá-los.
4. Se o Power BI pedir credenciais, escolha **Anônimo**. Se pedir o nível de privacidade, escolha **Público**.
5. Para guardar uma cópia com os dados, use **Arquivo > Salvar como** e escolha `.pbix`.

Os dados vêm deste repositório. Para usar os arquivos do computador, troque o parâmetro `FonteDados` pelo caminho da pasta `dados\brutos\`, com a barra no final.

## Como reproduzir

```bash
pip install -r requirements.txt
python scripts/gerar_dados.py
python scripts/montar_sqlite.py
python scripts/conferir_numeros.py
python scripts/gerar_planilha_controle.py
python scripts/gerar_graficos.py
```

## Autor

Vitor Argolo, em transição da área administrativa para análise de dados. [GitHub](https://github.com/VitorArgolo-BI)
