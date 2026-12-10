# Pipeline de Indicadores Econômicos e Varejo

Pipeline de dados automatizado que busca juros, inflação e vendas do varejo em duas APIs públicas, valida cada lote e carrega os dados no Google BigQuery para análise no Power BI.

> **Status:** em desenvolvimento. O pipeline e os testes estão prontos; falta a primeira carga no Google Cloud e o dashboard em Power BI.

## Fluxo

```
API do Banco Central (Selic e IPCA) ─┐
                                     ├─> Python ─> Cloud Storage ─> BigQuery ─> Power BI
API do IBGE (vendas do varejo) ──────┘
          (agendado todo dia no GitHub Actions)
```

1. **Extração:** busca as séries nas APIs, com nova tentativa automática se a API oscilar.
2. **Validação:** cada lote é conferido (tabela vazia, valores vazios, datas repetidas, valores fora da faixa esperada e datas no futuro). Se algo falhar, o pipeline para e não grava dado ruim.
3. **Tratamento:** junta as três séries em uma tabela mensal e calcula a variação das vendas contra o mesmo mês do ano anterior.
4. **Carga:** salva os CSVs, envia ao Cloud Storage e carrega no BigQuery. Cada execução substitui a tabela inteira (`WRITE_TRUNCATE`), então o pipeline pode rodar todo dia sem duplicar linhas.

## Fontes de dados

| Dado | Fonte | Frequência |
| --- | --- | --- |
| Selic meta (% ao ano), série 432 | [Banco Central, SGS](https://dadosabertos.bcb.gov.br/) | Diária |
| IPCA (% no mês), série 433 | [Banco Central, SGS](https://dadosabertos.bcb.gov.br/) | Mensal |
| Volume de vendas do varejo (índice, 2022 = 100), tabela 8880 | [IBGE, SIDRA (PMC)](https://sidra.ibge.gov.br/tabela/8880) | Mensal |

Período: últimos 5 anos, atualizado a cada execução.

## Perguntas de negócio

| Pergunta | Por que importa para um gestor | A base responde? |
| --- | --- | --- |
| Quando os juros sobem, as vendas do varejo desaceleram? | Juro alto encarece o crédito e o parcelamento; ajuda a planejar metas e estoque | Mostra as duas séries lado a lado e permite medir a relação. **Não prova causa:** outros fatores também mexem nas vendas |
| A inflação está acelerando ou desacelerando? | Inflação alta corrói o poder de compra e pressiona preços e margens | Sim, mês a mês |
| Em quais meses o varejo cresceu acima do ano anterior? | Mostra se a queda ou alta é sazonal ou de tendência | Sim, pela variação contra o mesmo mês do ano anterior |
| Quais categorias ou regiões vendem mais? | Define onde investir | **Não:** a série usada é o total do Brasil. Seria preciso buscar outras tabelas do IBGE |
| Como está o endividamento das famílias? | Explica parte do consumo | **Não:** exigiria outras séries do Banco Central |

## Estrutura

```
pipeline-indicadores-varejo/
├── .github/workflows/pipeline.yml   # agendamento diário no GitHub Actions
├── src/
│   ├── extrair.py    # 1. busca nas APIs
│   ├── validar.py    # 2. checagens de qualidade
│   ├── tratar.py     # 3. tabela mensal
│   └── carregar.py   # 4. CSV, Cloud Storage e BigQuery
├── tests/test_pipeline.py           # testes com dados de exemplo (rodam sem internet)
├── dados/                           # CSVs gerados (não versionados)
├── pipeline.py                      # roda as 4 etapas
└── requirements.txt
```

## Tabelas geradas no BigQuery

| Tabela | Conteúdo |
| --- | --- |
| `selic_diaria` | Selic meta por dia |
| `ipca_mensal` | IPCA por mês |
| `varejo_mensal` | Índice de volume de vendas do varejo por mês |
| `indicadores_mensais` | Uma linha por mês com `indice_varejo`, `var_varejo_12m`, `selic_meta` e `ipca_mes` (a tabela usada no Power BI) |

## Como rodar

**No computador, sem nuvem** (só baixa, valida e salva os CSVs em `dados/`):

```bash
pip install -r requirements.txt
python -m pytest
python pipeline.py --local
```

**Com o Google Cloud:**

1. No Google Cloud, crie um bucket no Cloud Storage e um dataset no BigQuery chamado `indicadores`.
2. Crie uma conta de serviço com os papéis *Storage Object Admin*, *BigQuery Data Editor* e *BigQuery Job User*, e baixe a chave JSON.
3. No GitHub, em *Settings > Secrets and variables > Actions*:
   - em **Secrets**, crie `GCP_SA_KEY` com o conteúdo da chave JSON;
   - em **Variables**, crie `GCP_PROJECT`, `GCS_BUCKET` e `BQ_DATASET`.
4. Na aba *Actions*, rode o workflow "Pipeline diário" manualmente para testar. Depois ele roda sozinho todo dia às 7h.

Enquanto a variável `GCP_PROJECT` não existir, o workflow roda em modo local: testa as APIs e a validação todo dia, sem tentar acessar o Google Cloud.

A chave JSON nunca vai para o repositório: o `.gitignore` bloqueia arquivos `.json`.

## Tecnologias

Python · Pandas · Requests · APIs REST · Google Cloud Storage · BigQuery · GitHub Actions · Pytest · Power BI

---

**Leandro Gomes** · Analista de Dados
[GitHub](https://github.com/leandroanalytics) · [LinkedIn](https://linkedin.com/in/leandroanalytics)
