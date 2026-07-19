"""
Executa todos os arquivos .sql da pasta queries/ contra o DuckDB e imprime
os resultados no terminal.

Cada arquivo pode conter mais de um comando SQL separado por ";" -- cada
bloco e executado e exibido separadamente.
"""

from pathlib import Path

import duckdb
import pandas as pd

DB_PATH = Path("data/anvisa.duckdb")
QUERIES_DIR = Path("queries")


def blocos_sql(texto: str) -> list[str]:
    """
    Divide o arquivo em comandos separados por ";".

    O split e feito com um scanner que ignora ";" dentro de comentarios (--)
    e de literais de texto ('...'), porque os comentarios destes arquivos
    contem pontuacao (ex.: "nao possui data explicita; usamos o proxy").
    """
    comandos: list[str] = []
    atual: list[str] = []
    em_comentario = False
    em_texto = False
    i = 0

    while i < len(texto):
        char = texto[i]
        proximo = texto[i + 1] if i + 1 < len(texto) else ""

        if em_comentario:
            if char == "\n":
                em_comentario = False
        elif em_texto:
            if char == "'":
                em_texto = False
        elif char == "-" and proximo == "-":
            em_comentario = True
        elif char == "'":
            em_texto = True
        elif char == ";":
            comandos.append("".join(atual))
            atual = []
            i += 1
            continue

        atual.append(char)
        i += 1

    comandos.append("".join(atual))

    # Descarta blocos que sobraram so com comentario ou espaco em branco.
    uteis = []
    for comando in comandos:
        codigo = "\n".join(
            linha
            for linha in comando.splitlines()
            if linha.strip() and not linha.strip().startswith("--")
        )
        if codigo.strip():
            uteis.append(comando.strip())
    return uteis


def main() -> None:
    if not DB_PATH.exists():
        raise FileNotFoundError(f"{DB_PATH} nao existe. Rode src/load.py primeiro.")

    pd.set_option("display.width", 200)
    pd.set_option("display.max_columns", 50)
    pd.set_option("display.max_colwidth", 45)

    con = duckdb.connect(str(DB_PATH), read_only=True)

    for caminho in sorted(QUERIES_DIR.glob("*.sql")):
        comandos = blocos_sql(caminho.read_text(encoding="utf-8"))
        for indice, comando in enumerate(comandos, start=1):
            titulo = caminho.name
            if len(comandos) > 1:
                titulo += f"  [bloco {indice}/{len(comandos)}]"

            print("\n" + "=" * 100)
            print(titulo)
            print("=" * 100)

            try:
                resultado = con.execute(comando).df()
            except duckdb.Error as erro:
                print(f"ERRO ao executar: {erro}")
                continue

            print(resultado.to_string(index=False))
            print(f"({len(resultado)} linhas)")

    con.close()


if __name__ == "__main__":
    main()
