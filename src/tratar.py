"""
Etapa 3 - TRATAMENTO
Junta as três séries em uma tabela mensal, pronta para o Power BI.
"""


def montar_tabela_mensal(selic, ipca, varejo):
    """Cria uma linha por mês com Selic, IPCA e vendas do varejo."""

    # Selic: a série é diária, então pegamos o último valor de cada mês
    selic = selic.copy()
    selic["mes"] = selic["data"].dt.to_period("M")
    selic_mensal = selic.groupby("mes")["valor"].last().reset_index()
    selic_mensal.columns = ["mes", "selic_meta"]

    # IPCA: já é mensal
    ipca = ipca.copy()
    ipca["mes"] = ipca["data"].dt.to_period("M")
    ipca_mensal = ipca[["mes", "valor"]]
    ipca_mensal.columns = ["mes", "ipca_mes"]

    # Varejo: mensal; calculamos a variação contra o mesmo mês do ano anterior
    varejo = varejo.copy().sort_values("data")
    varejo["mes"] = varejo["data"].dt.to_period("M")
    varejo["var_varejo_12m"] = (varejo["indice_varejo"].pct_change(12) * 100).round(2)
    varejo_mensal = varejo[["mes", "indice_varejo", "var_varejo_12m"]]

    # Junta tudo pelo mês (fica só o mês que tem as três informações)
    tabela = varejo_mensal.merge(selic_mensal, on="mes", how="inner")
    tabela = tabela.merge(ipca_mensal, on="mes", how="inner")

    # Volta o mês para data (1º dia do mês), que o BigQuery e o Power BI entendem
    tabela["mes"] = tabela["mes"].dt.to_timestamp()
    tabela = tabela.sort_values("mes").reset_index(drop=True)

    print(f"Tabela mensal: {len(tabela)} meses")
    return tabela
