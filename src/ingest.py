"""
Ingestao dos dados abertos de medicamentos registrados da ANVISA.

Baixa o CSV publico, salva em data/raw/medicamentos.csv e detecta o encoding
correto (CSVs do governo brasileiro costumam vir em latin-1 e separados por ";").
"""

import ssl
from pathlib import Path

import certifi
import pandas as pd
import requests

URL = "https://dados.anvisa.gov.br/dados/DADOS_ABERTOS_MEDICAMENTOS.csv"
RAW_PATH = Path("data/raw/medicamentos.csv")
ENCODINGS = ["utf-8", "latin-1", "iso-8859-1"]
SEPARADORES = [";", ","]

# O servidor da ANVISA nao envia o certificado intermediario da cadeia TLS
# (openssl: "unable to verify the first certificate"). Baixamos o intermediario
# indicado no campo AIA do certificado e montamos um bundle proprio.
# Isso NAO enfraquece a verificacao: o intermediario so e aceito porque sua
# assinatura encadeia ate uma raiz confiavel que ja vem no certifi.
INTERMEDIARIO_URL = (
    "http://crt.sectigo.com/SectigoPublicServerAuthenticationCAOVR36.crt"
)
BUNDLE_PATH = Path("data/raw/.ca_bundle_anvisa.pem")


def montar_ca_bundle(destino: Path = BUNDLE_PATH) -> Path:
    """Gera um CA bundle = raizes do certifi + intermediario ausente da ANVISA."""
    if destino.exists():
        return destino

    destino.parent.mkdir(parents=True, exist_ok=True)
    print("Montando CA bundle (servidor da ANVISA nao envia o intermediario)...")

    resposta = requests.get(INTERMEDIARIO_URL, timeout=60)
    resposta.raise_for_status()

    # O arquivo do Sectigo vem em DER; convertemos para PEM.
    intermediario_pem = ssl.DER_cert_to_PEM_cert(resposta.content)

    destino.write_text(
        certifi.contents() + "\n" + intermediario_pem, encoding="ascii"
    )
    return destino


def baixar(url: str = URL, destino: Path = RAW_PATH) -> Path:
    """Baixa o CSV em streaming para nao carregar tudo em memoria."""
    destino.parent.mkdir(parents=True, exist_ok=True)
    print(f"Baixando: {url}")

    resposta = requests.get(
        url, stream=True, timeout=300, verify=str(montar_ca_bundle())
    )
    resposta.raise_for_status()

    total = 0
    with open(destino, "wb") as arquivo:
        for bloco in resposta.iter_content(chunk_size=1 << 20):
            arquivo.write(bloco)
            total += len(bloco)

    print(f"Salvo em {destino} ({total / 1024 / 1024:.1f} MB)")
    return destino


def detectar_formato(caminho: Path = RAW_PATH) -> tuple[str, str]:
    """Retorna (encoding, separador) que produz mais de uma coluna sem erro."""
    for encoding in ENCODINGS:
        for sep in SEPARADORES:
            try:
                amostra = pd.read_csv(
                    caminho, encoding=encoding, sep=sep, nrows=50, dtype=str
                )
            except (UnicodeDecodeError, pd.errors.ParserError):
                continue
            if amostra.shape[1] > 1:
                print(f"Formato detectado: encoding={encoding!r} sep={sep!r}")
                return encoding, sep

    raise RuntimeError("Nao foi possivel detectar encoding/separador do arquivo.")


def main() -> None:
    baixar()
    encoding, sep = detectar_formato()

    df = pd.read_csv(RAW_PATH, encoding=encoding, sep=sep, dtype=str)

    print(f"\nLinhas baixadas: {len(df):,}")
    print(f"Colunas: {df.shape[1]}")
    print("\nPrimeiras colunas encontradas:")
    for coluna in df.columns[:15]:
        print(f"  - {coluna}")


if __name__ == "__main__":
    main()
