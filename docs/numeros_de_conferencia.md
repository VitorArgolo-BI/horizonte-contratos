# Números de conferência

Calculados sobre `dados/horizonte_planalto.db`, com data-base em 30/11/2026. As consultas SQL e a análise em pandas chegaram aos mesmos valores. Compare com as medidas do Power BI, usando os mesmos filtros.

## Contratos ativos

| Situação | Contratos | Valor Atual (R$) |
| --- | ---: | ---: |
| Contratos ativos | 135 | 69.288.135 |
| Com alguma pendência | 43 | 26.598.264 |
| Certidão vencida ou ausente | 17 | 8.738.552 |
| Aditivos acima do limite | 11 | 7.794.832 |
| Prazo vencido e contrato ativo | 13 | 8.603.583 |
| Fornecedor com cadastro irregular | 7 | 4.613.237 |

## Contratos ativos por obra

| Obra | Contratos | Com pendência | Prioridade alta |
| --- | ---: | ---: | ---: |
| Centro Empresarial Ipê Branco | 16 | 7 | 3 |
| Centro Logístico Samambaia | 20 | 5 | 3 |
| Condomínio Parque dos Buritis | 17 | 5 | 0 |
| Edifício Candeeiro | 22 | 9 | 3 |
| Galpão Logístico Anápolis | 12 | 4 | 1 |
| Residencial Flor de Pequi | 23 | 5 | 0 |
| Residencial Jardim das Araras | 9 | 3 | 0 |
| Residencial Águas do Cerrado | 16 | 5 | 1 |

## Certidões exigidas dos fornecedores com contrato ativo

| Tipo | Exigidas | Vencidas | Ausentes | Vencem em 15 dias |
| --- | ---: | ---: | ---: | ---: |
| CRF FGTS | 75 | 6 | 0 | 33 |
| CND Municipal | 75 | 3 | 2 | 9 |
| CND Estadual | 75 | 3 | 0 | 17 |
| CNDT Trabalhista | 75 | 1 | 0 | 2 |
| CND Federal | 75 | 1 | 0 | 1 |

## Pagamentos

| UF | Período | Pago (R$) | Pago Irregular (R$) | % Pago Irregular | % Conferido |
| --- | --- | ---: | ---: | ---: | ---: |
| DF | Até mar/2026 | 14.082.104 | 459.878 | 3,3 | 87,9 |
| DF | Desde abr/2026 | 16.889.553 | 1.585.833 | 9,4 | 32,9 |
| GO | Até mar/2026 | 46.503.595 | 4.045.304 | 8,7 | 93,9 |
| GO | Desde abr/2026 | 22.032.467 | 1.051.813 | 4,8 | 91,7 |
| Total | Todo o período | 99.507.718 | 7.142.828 | 7,2 | 81,5 |

## Aditivos

| Indicador | Valor |
| --- | ---: |
| Aditivos | 158 |
| Valor acrescido (R$) | 5.660.481 |
| Contratos acima do limite, ativos e encerrados | 18 |
| Valor acima do limite (R$) | 1.251.839 |
| Aditivos sem aprovador | 34 |
| Aditivos assinados após o vencimento | 18 |
| Pago após o fim do contrato (R$) | 1.393.315 |
