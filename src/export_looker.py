"""
Exporta um CSV achatado e pronto para o Looker Studio.

Le a tabela `medicamentos` do DuckDB e grava dashboard/medicamentos_looker.csv.

Decisoes de modelagem para o Looker:
  - `quantidade` = 1 por linha; o Looker soma essa metrica nas agregacoes.
  - `vigencia` e derivada de data_vencimento_registro, ja que
    situacao_registro so tem 'Ativo'/'Inativo' no dataset real.
  - `ano_registro` sai como inteiro; datas saem em ISO (YYYY-MM-DD), formato
    que o Looker reconhece sem configuracao extra.
  - Se passar de LIMITE_LINHAS, restringe a registros com situacao 'Ativo'.
"""

from pathlib import Path

import duckdb

DB_PATH = Path("data/anvisa.duckdb")
SAIDA = Path("dashboard/medicamentos_looker.csv")
LIMITE_LINHAS = 500_000

SELECT_BASE = """
    SELECT
        nome_empresa                                   AS laboratorio,
        cnpj_empresa                                   AS cnpj,
        COALESCE(categoria_regulatoria, 'Não informado') AS categoria,
        situacao_registro                              AS situacao,
        CASE
            WHEN data_vencimento_registro IS NULL         THEN 'Sem informação'
            WHEN data_vencimento_registro >= CURRENT_DATE THEN 'Vigente'
            ELSE 'Vencido'
        END                                            AS vigencia,
        ano_registro,
        strftime(data_finalizacao_processo, '%Y-%m-%d') AS data_registro,
        strftime(data_vencimento_registro, '%Y-%m-%d')  AS data_vencimento,
        nome_produto                                   AS produto,
        COALESCE(classe_terapeutica, 'Não informada')  AS classe_terapeutica,
        COALESCE(principio_ativo, 'Não informado')     AS principio_ativo,
        1                                              AS quantidade
    FROM medicamentos
"""


def main() -> None:
    if not DB_PATH.exists():
        raise FileNotFoundError(f"{DB_PATH} nao existe. Rode src/load.py primeiro.")

    SAIDA.parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(DB_PATH), read_only=True)

    (total,) = con.execute("SELECT COUNT(*) FROM medicamentos").fetchone()

    filtro = ""
    if total > LIMITE_LINHAS:
        filtro = "WHERE situacao_registro = 'Ativo'"
        print(
            f"Dataset com {total:,} linhas excede o limite de "
            f"{LIMITE_LINHAS:,}; exportando apenas registros ativos."
        )

    consulta = f"{SELECT_BASE} {filtro} ORDER BY ano_registro DESC NULLS LAST"

    # COPY grava direto do DuckDB, sem passar por pandas.
    con.execute(f"COPY ({consulta}) TO ? (HEADER, DELIMITER ',')", [str(SAIDA)])

    (exportadas,) = con.execute(f"SELECT COUNT(*) FROM ({consulta})").fetchone()
    colunas = [d[0] for d in con.execute(f"{consulta} LIMIT 0").description]

    print(f"Arquivo   : {SAIDA}")
    print(f"Linhas    : {exportadas:,}")
    print(f"Tamanho   : {SAIDA.stat().st_size / 1024 / 1024:.2f} MB")
    print(f"Colunas   : {len(colunas)}")
    for coluna in colunas:
        print(f"  - {coluna}")

    con.close()


if __name__ == "__main__":
    main()
