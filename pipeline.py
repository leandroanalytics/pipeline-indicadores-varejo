"""
Pipeline de Indicadores Econômicos e Varejo
Autor: Leandro Gomes

Fluxo: APIs (Banco Central e IBGE) -> Python -> Cloud Storage -> BigQuery -> Power BI

Como rodar:
    python pipeline.py --local   # só baixa, valida e salva os CSVs na pasta dados/
    python pipeline.py           # faz tudo, incluindo Cloud Storage e BigQuery
"""

import argparse
import os
from datetime import date

from src.carregar import carregar_no_bigquery, enviar_para_gcs, salvar_csv
from src.extrair import (
    CODIGO_IPCA,
    CODIGO_SELIC,
    buscar_serie_bcb,
    buscar_vendas_varejo,
)
from src.tratar import montar_tabela_mensal
from src.validar import validar_lote

ANOS_DE_HISTORICO = 5


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--local", action="store_true", help="não envia para a nuvem")
    args = parser.parse_args()

    # Período: os últimos 5 anos até hoje
    hoje = date.today()
    inicio = hoje.replace(year=hoje.year - ANOS_DE_HISTORICO)
    data_inicial = inicio.strftime("%d/%m/%Y")
    data_final = hoje.strftime("%d/%m/%Y")

    print("=== 1. Extração ===")
    selic = buscar_serie_bcb(CODIGO_SELIC, data_inicial, data_final)
    ipca = buscar_serie_bcb(CODIGO_IPCA, data_inicial, data_final)
    varejo = buscar_vendas_varejo(ultimos_meses=ANOS_DE_HISTORICO * 12)

    print("\n=== 2. Validação ===")
    validar_lote(selic, "selic", "valor", minimo=0, maximo=30)
    validar_lote(ipca, "ipca", "valor", minimo=-3, maximo=5)
    validar_lote(varejo, "varejo", "indice_varejo", minimo=30, maximo=300)

    print("\n=== 3. Tratamento ===")
    mensal = montar_tabela_mensal(selic, ipca, varejo)

    print("\n=== 4. Carga ===")
    tabelas = {
        "selic_diaria": selic,
        "ipca_mensal": ipca,
        "varejo_mensal": varejo,
        "indicadores_mensais": mensal,
    }
    arquivos = {nome: salvar_csv(df, nome) for nome, df in tabelas.items()}

    if args.local:
        print("\nModo local: os CSVs ficaram na pasta dados/. Fim.")
        return

    # Configurações da nuvem vêm de variáveis de ambiente (nunca no código)
    projeto = os.environ["GCP_PROJECT"]
    bucket = os.environ["GCS_BUCKET"]
    dataset = os.environ.get("BQ_DATASET", "indicadores")

    for nome, caminho in arquivos.items():
        uri = enviar_para_gcs(caminho, bucket, projeto)
        carregar_no_bigquery(uri, projeto, dataset, nome)

    print("\nPipeline concluído com sucesso.")


if __name__ == "__main__":
    main()
