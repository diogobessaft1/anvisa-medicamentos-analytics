"""
Carga dos dados limpos no DuckDB.

Le data/processed/medicamentos_clean.csv e cria a tabela `medicamentos`
no banco data/anvisa.duckdb.
"""

from pathlib import Path

import duckdb

CLEAN_PATH = Path("data/processed/medicamentos_clean.csv")
DB_PATH = Path("data/anvisa.duckdb")
TABELA = "medicamentos"


def main() -> None:
    if not CLEAN_PATH.exists():
        raise FileNotFoundError(
            f"{CLEAN_PATH} nao encontrado. Rode src/transform.py primeiro."
        )

    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(DB_PATH))

    # read_csv com header e inferencia de tipos; o CSV limpo ja esta em UTF-8.
    # numero_registro_produto e numero_processo sao identificadores, nao numeros:
    # forcamos VARCHAR para nao perder zeros a esquerda.
    con.execute(f"""
        CREATE OR REPLACE TABLE {TABELA} AS
        SELECT * FROM read_csv(
            ?,
            header = true,
            sample_size = -1,
            types = {{
                'numero_registro_produto': 'VARCHAR',
                'numero_processo': 'VARCHAR'
            }}
        )
    """, [str(CLEAN_PATH)])

    (total,) = con.execute(f"SELECT COUNT(*) FROM {TABELA}").fetchone()

    print(f"Banco     : {DB_PATH}")
    print(f"Tabela    : {TABELA}")
    print(f"SELECT COUNT(*) FROM {TABELA} -> {total:,}")
    print("\nSchema da tabela:")
    for linha in con.execute(f"DESCRIBE {TABELA}").fetchall()[:20]:
        nome, tipo = linha[0], linha[1]
        print(f"  {nome:<30} {tipo}")

    con.close()


if __name__ == "__main__":
    main()
