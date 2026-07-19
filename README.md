# Análise de Medicamentos Registrados na ANVISA

![Python](https://img.shields.io/badge/Python-3.14-3776AB?style=flat&logo=python&logoColor=white)
![pandas](https://img.shields.io/badge/pandas-3.0.3-150458?style=flat&logo=pandas&logoColor=white)
![DuckDB](https://img.shields.io/badge/DuckDB-1.5.4-FFF000?style=flat&logo=duckdb&logoColor=black)
![Status](https://img.shields.io/badge/status-em%20desenvolvimento-yellow?style=flat)

Pipeline de dados end-to-end (ingestão → transformação → carga → análise → dashboard)
sobre os dados abertos de medicamentos registrados no Brasil.

---

## Pergunta de Negócio

> **Qual o perfil dos medicamentos registrados no Brasil?**
> Quais laboratórios dominam por categoria, qual a distribuição entre
> genérico / referência / similar, e como isso evoluiu ao longo dos anos?

Desdobrada em quatro perguntas analíticas, uma por query em [`queries/`](queries/):

| # | Pergunta | Query |
|---|----------|-------|
| 1 | Quais empresas concentram mais registros? | `01_top_laboratorios.sql` |
| 2 | Como se distribuem as categorias regulatórias? | `02_distribuicao_categoria.sql` |
| 3 | Como o volume de registros evoluiu por ano e categoria? | `03_evolucao_por_ano.sql` |
| 4 | Qual a situação e a vigência dos registros? | `04_situacao_registros.sql` |

---

## Stack

| Camada | Tecnologia |
|--------|-----------|
| Ingestão | `requests` (download em streaming + montagem de CA bundle) |
| Transformação | `pandas` |
| Armazenamento analítico | `DuckDB` |
| Consultas | `SQL` (window functions, CTEs) |
| Visualização | Looker Studio |
| Exploração | `Jupyter` |

---

## Estrutura do Projeto

```
anvisa-medicamentos-analytics/
├── data/
│   ├── raw/                        # CSV bruto da ANVISA (não versionado)
│   │   └── medicamentos.csv
│   ├── processed/
│   │   └── medicamentos_clean.csv  # dados limpos
│   └── anvisa.duckdb               # banco analítico (não versionado)
├── src/
│   ├── ingest.py                   # download + detecção de encoding
│   ├── transform.py                # limpeza e padronização
│   ├── load.py                     # carga no DuckDB
│   ├── run_queries.py              # executa as queries de queries/
│   └── export_looker.py            # CSV achatado para o Looker Studio
├── queries/
│   ├── 01_top_laboratorios.sql
│   ├── 02_distribuicao_categoria.sql
│   ├── 03_evolucao_por_ano.sql
│   └── 04_situacao_registros.sql
├── dashboard/
│   └── medicamentos_looker.csv     # fonte de dados do dashboard
├── notebooks/                      # exploração ad-hoc
├── requirements.txt
└── README.md
```

---

## Como Rodar (Windows)

```powershell
# 1. Clonar e entrar na pasta
git clone https://github.com/<seu-usuario>/anvisa-medicamentos-analytics.git
cd anvisa-medicamentos-analytics

# 2. Criar e ativar o ambiente virtual
py -3 -m venv .venv
.venv\Scripts\activate

# 3. Instalar as dependências
pip install -r requirements.txt

# 4. Rodar o pipeline na ordem
python src\ingest.py         # baixa o CSV para data/raw/
python src\transform.py      # gera data/processed/medicamentos_clean.csv
python src\load.py           # cria data/anvisa.duckdb
python src\run_queries.py    # executa as 4 queries e imprime os resultados
python src\export_looker.py  # gera dashboard/medicamentos_looker.csv
```

---

## Fonte dos Dados

- **Órgão:** ANVISA — Agência Nacional de Vigilância Sanitária
- **Portal:** https://dados.anvisa.gov.br/dados/
- **Arquivo:** [`DADOS_ABERTOS_MEDICAMENTOS.csv`](https://dados.anvisa.gov.br/dados/DADOS_ABERTOS_MEDICAMENTOS.csv)
- **Volume:** 43.323 linhas brutas → **39.887** após remoção de duplicatas
- **Codificação:** `latin-1`, separador `;`
- **Cobertura temporal:** registros de 1950 a 2026

### Colunas originais

`TIPO_PRODUTO`, `NOME_PRODUTO`, `DATA_FINALIZACAO_PROCESSO`, `CATEGORIA_REGULATORIA`,
`NUMERO_REGISTRO_PRODUTO`, `DATA_VENCIMENTO_REGISTRO`, `NUMERO_PROCESSO`,
`CLASSE_TERAPEUTICA`, `EMPRESA_DETENTORA_REGISTRO`, `SITUACAO_REGISTRO`, `PRINCIPIO_ATIVO`

### Tratamentos aplicados (`src/transform.py`)

O dataset bruto tem várias inconsistências de origem, todas tratadas no pipeline:

| Problema encontrado | Tratamento |
|---------------------|-----------|
| 3.436 linhas 100% duplicadas | removidas |
| `DATA_VENCIMENTO_REGISTRO` não é data — vem como `MMYYYY` | convertida para o 1º dia do mês; valores truncados (`03200`) viram nulo |
| Datas com anos absurdos (ex.: ano 1) | 36 registros com ano fora de 1950–2100 descartados |
| `EMPRESA_DETENTORA_REGISTRO` = `"CNPJ - RAZÃO SOCIAL"` | separada em `cnpj_empresa` e `nome_empresa`, com split **apenas no primeiro** `" - "` (há razões sociais que contêm o separador, ex.: `SANOFI - SYNTHELABO`) |
| Categorias com variação de caixa (`DINAMIZADO` / `Dinamizado`) | normalizadas para rótulo canônico |
| Valor corrompido na origem (`FITOTER?PICO`) | mapeado para `Fitoterápico` |
| Valores truncados em 12 caracteres (`Gases Medici`, `Produto de T`) | expandidos para o rótulo completo |
| `SITUACAO_REGISTRO` só tem `Ativo`/`Inativo` | vigência (`Vigente`/`Vencido`) derivada da data de vencimento |

> **Nota sobre TLS:** o servidor da ANVISA não envia o certificado intermediário
> da cadeia TLS, o que quebra a verificação padrão do `requests`. O `src/ingest.py`
> baixa o intermediário indicado no campo AIA do certificado e monta um CA bundle
> próprio. A verificação do certificado **permanece ativa** — o intermediário só é
> aceito porque encadeia até uma raiz confiável do `certifi`.

---

## Conclusões

> Em construção — será preenchido após análise do dashboard

---

## Dashboard

> Link do Looker Studio será adicionado após publicação
