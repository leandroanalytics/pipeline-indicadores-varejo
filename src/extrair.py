"""
Etapa 1 - EXTRAÇÃO
Busca os dados nas duas APIs públicas:
- Banco Central (SGS): Selic meta e IPCA
- IBGE (SIDRA): índice de volume de vendas do varejo (PMC)
"""

import time

import pandas as pd
import requests

# Códigos das séries no SGS do Banco Central
CODIGO_SELIC = 432  # Selic meta (% ao ano), valor diário
CODIGO_IPCA = 433   # IPCA (% no mês)


def baixar_json(url, parametros=None, tentativas=3):
    """Faz a requisição e tenta de novo se der erro (a API às vezes oscila)."""
    for tentativa in range(1, tentativas + 1):
        try:
            resposta = requests.get(url, params=parametros, timeout=60)
            resposta.raise_for_status()  # gera erro se o status não for 200
            return resposta.json()
        except requests.RequestException as erro:
            print(f"Tentativa {tentativa} falhou: {erro}")
            if tentativa == tentativas:
                raise  # na última tentativa, desiste e mostra o erro
            time.sleep(5 * tentativa)  # espera um pouco antes de tentar de novo


def converter_serie_bcb(dados, codigo):
    """Transforma o JSON do Banco Central em tabela."""
    df = pd.DataFrame(dados)
    df["data"] = pd.to_datetime(df["data"], format="%d/%m/%Y")
    df["valor"] = pd.to_numeric(df["valor"], errors="coerce")
    df["codigo_serie"] = codigo
    return df


def buscar_serie_bcb(codigo, data_inicial, data_final):
    """Busca uma série do Banco Central entre duas datas (formato dd/mm/aaaa)."""
    url = f"https://api.bcb.gov.br/dados/serie/bcdata.sgs.{codigo}/dados"
    parametros = {
        "formato": "json",
        "dataInicial": data_inicial,
        "dataFinal": data_final,
    }
    dados = baixar_json(url, parametros)
    df = converter_serie_bcb(dados, codigo)
    print(f"Série {codigo}: {len(df)} linhas baixadas")
    return df


def converter_varejo_ibge(dados):
    """Transforma o JSON do SIDRA em tabela.

    O SIDRA devolve uma lista em que a primeira linha é o cabeçalho
    (o nome de cada coluna) e as demais são os dados.
    """
    cabecalho = dados[0]
    linhas = dados[1:]

    df = pd.DataFrame(linhas).rename(columns=cabecalho)
    df = df[["Mês (Código)", "Valor"]]
    df.columns = ["mes_codigo", "indice_varejo"]

    df["data"] = pd.to_datetime(df["mes_codigo"], format="%Y%m")
    # "..." ou "-" significam valor não disponível: viram vazio (NaN)
    df["indice_varejo"] = pd.to_numeric(df["indice_varejo"], errors="coerce")
    return df[["data", "indice_varejo"]]


def buscar_vendas_varejo(ultimos_meses):
    """Busca o índice de volume de vendas do varejo (Brasil, base 2022 = 100)."""
    url = (
        "https://apisidra.ibge.gov.br/values/t/8880/n1/all/v/7169"
        f"/p/last%20{ultimos_meses}/c11046/56734"
    )
    dados = baixar_json(url)
    df = converter_varejo_ibge(dados)
    print(f"Varejo (IBGE): {len(df)} meses baixados")
    return df
