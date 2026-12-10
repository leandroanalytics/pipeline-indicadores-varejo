"""
Etapa 2 - VALIDAÇÃO
Confere cada lote antes de carregar. Se algo estiver errado, o pipeline
para e mostra o motivo, em vez de gravar dado ruim no BigQuery.
"""

import pandas as pd


def validar_lote(df, nome, coluna_valor, minimo, maximo):
    """Faz as checagens básicas de qualidade em uma tabela."""
    problemas = []

    if df.empty:
        problemas.append("a tabela veio vazia")
    else:
        nulos = df[coluna_valor].isnull().sum()
        if nulos > 0:
            problemas.append(f"{nulos} valores vazios em '{coluna_valor}'")

        duplicadas = df["data"].duplicated().sum()
        if duplicadas > 0:
            problemas.append(f"{duplicadas} datas repetidas")

        fora_da_faixa = df[(df[coluna_valor] < minimo) | (df[coluna_valor] > maximo)]
        if len(fora_da_faixa) > 0:
            problemas.append(
                f"{len(fora_da_faixa)} valores fora da faixa esperada ({minimo} a {maximo})"
            )

        if df["data"].max() > pd.Timestamp.today():
            problemas.append("existem datas no futuro")

    if problemas:
        raise ValueError(f"Lote '{nome}' reprovado: " + "; ".join(problemas))

    print(f"Lote '{nome}' aprovado: {len(df)} linhas")
    return True
