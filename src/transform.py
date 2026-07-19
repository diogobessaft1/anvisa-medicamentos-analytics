"""
Transformacao e limpeza dos dados de medicamentos da ANVISA.

Le o CSV bruto (latin-1, separado por ";"), padroniza colunas, trata as datas
e grava data/processed/medicamentos_clean.csv em UTF-8.

Particularidades reais do dataset tratadas aqui:
  - DATA_FINALIZACAO_PROCESSO vem como DD/MM/YYYY, com alguns anos absurdos
    (ano 1, por exemplo), que sao descartados.
  - DATA_VENCIMENTO_REGISTRO nao e uma data completa: vem como MMYYYY. Alguns
    valores estao truncados ("03200") e sao irrecuperaveis -> viram nulo.
  - EMPRESA_DETENTORA_REGISTRO vem como "CNPJ - RAZAO SOCIAL". O split e feito
    apenas no primeiro " - ", pois ha razoes sociais que contem " - "
    (ex.: "SANOFI - SYNTHELABO FARMACEUTICA LTDA").
  - CATEGORIA_REGULATORIA tem variacoes de caixa, um valor corrompido na origem
    ("FITOTER?PICO") e valores truncados em 12 caracteres ("Gases Medici").
"""

import re
import unicodedata
from pathlib import Path

import pandas as pd

RAW_PATH = Path("data/raw/medicamentos.csv")
CLEAN_PATH = Path("data/processed/medicamentos_clean.csv")
ENCODING = "latin-1"
SEP = ";"

# Anos fora dessa faixa sao ruido de digitacao na origem.
ANO_MIN, ANO_MAX = 1950, 2100

# Chave normalizada (sem acento, maiuscula) -> rotulo canonico.
CATEGORIAS_CANONICAS = {
    "SIMILAR": "Similar",
    "GENERICO": "Genérico",
    "BAIXO RISCO": "Baixo Risco",
    "DINAMIZADO": "Dinamizado",
    "NOVO": "Novo",
    "ESPECIFICO": "Específico",
    "FITOTERAPICO": "Fitoterápico",
    "FITOTER?PICO": "Fitoterápico",  # corrompido na origem
    "BIOLOGICO": "Biológico",
    "GASES MEDICI": "Gases Medicinais",  # truncado na origem
    "RADIOFARMACO": "Radiofármaco",
    "PRODUTO DE T": "Produto de Terapia Avançada",  # truncado na origem
}


def sem_acento(texto: str) -> str:
    """Remove acentos preservando as letras base."""
    normalizado = unicodedata.normalize("NFKD", texto)
    return "".join(c for c in normalizado if not unicodedata.combining(c))


def padronizar_nome_coluna(nome: str) -> str:
    """lowercase, sem acento, sem caractere especial, espacos viram _."""
    nome = sem_acento(nome).strip().lower()
    nome = re.sub(r"[^\w\s]", "", nome)
    return re.sub(r"\s+", "_", nome)


def normalizar_categoria(valor: object) -> object:
    if pd.isna(valor):
        return pd.NA
    chave = re.sub(r"\s+", " ", sem_acento(str(valor)).strip().upper())
    return CATEGORIAS_CANONICAS.get(chave, str(valor).strip().title())


def parse_mmyyyy(serie: pd.Series) -> pd.Series:
    """Converte MMYYYY para o primeiro dia do mes; invalidos viram NaT."""
    limpo = serie.str.strip()
    # Só 6 dígitos exatos sao recuperaveis; truncados ("03200") viram nulo.
    valido = limpo.where(limpo.str.fullmatch(r"\d{6}", na=False))
    return pd.to_datetime(valido, format="%m%Y", errors="coerce")


def main() -> None:
    df = pd.read_csv(RAW_PATH, encoding=ENCODING, sep=SEP, dtype=str)
    linhas_antes = len(df)

    df.columns = [padronizar_nome_coluna(c) for c in df.columns]

    # 1. Remove linhas 100% duplicadas.
    df = df.drop_duplicates()
    linhas_apos_dedup = len(df)

    # 2. Limpa espacos em branco de todas as colunas de texto.
    for coluna in df.columns:
        df[coluna] = df[coluna].str.strip()

    # 3. Datas.
    colunas_data = []

    df["data_finalizacao_processo"] = pd.to_datetime(
        df["data_finalizacao_processo"], format="%d/%m/%Y", errors="coerce"
    )
    colunas_data.append("data_finalizacao_processo")

    df["data_vencimento_registro"] = parse_mmyyyy(df["data_vencimento_registro"])
    colunas_data.append("data_vencimento_registro")

    # 4. Ano de registro (com descarte de anos implausiveis).
    ano = df["data_finalizacao_processo"].dt.year
    anos_invalidos = int(((ano < ANO_MIN) | (ano > ANO_MAX)).sum())
    df["ano_registro"] = ano.where(ano.between(ANO_MIN, ANO_MAX)).astype("Int64")

    # 5. Separa CNPJ e razao social (split apenas no PRIMEIRO " - ").
    partes = df["empresa_detentora_registro"].str.split(" - ", n=1, expand=True)
    df["cnpj_empresa"] = partes[0].str.strip()
    df["nome_empresa"] = partes[1].str.strip()

    # 6. Normaliza a categoria regulatoria.
    df["categoria_regulatoria"] = df["categoria_regulatoria"].map(
        normalizar_categoria
    )

    CLEAN_PATH.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(CLEAN_PATH, index=False, encoding="utf-8")

    # ---------------------------------------------------------------- resumo
    print("=" * 62)
    print("RESUMO DA TRANSFORMACAO")
    print("=" * 62)
    print(f"Linhas antes                : {linhas_antes:,}")
    print(f"Duplicadas removidas        : {linhas_antes - linhas_apos_dedup:,}")
    print(f"Linhas depois               : {len(df):,}")
    print(f"Colunas                     : {df.shape[1]}")
    print()
    print("Colunas de data encontradas / convertidas:")
    for coluna in colunas_data:
        nulos = int(df[coluna].isna().sum())
        print(f"  - {coluna:<28} nulos apos conversao: {nulos:,}")
    print()
    print(f"Anos implausiveis descartados: {anos_invalidos:,}")
    validos = df["ano_registro"].dropna()
    print(f"Faixa de ano_registro        : {validos.min()} - {validos.max()}")
    print()
    print("Colunas finais:")
    for coluna in df.columns:
        print(f"  - {coluna}")
    print(f"\nArquivo salvo em: {CLEAN_PATH}")


if __name__ == "__main__":
    main()
