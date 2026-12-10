"""
Etapa 4 - CARGA
Salva o CSV, envia para o Cloud Storage e carrega no BigQuery.
"""

from pathlib import Path


def salvar_csv(df, nome, pasta="dados"):
    """Salva a tabela em CSV na pasta local."""
    Path(pasta).mkdir(exist_ok=True)
    caminho = Path(pasta) / f"{nome}.csv"
    df.to_csv(caminho, index=False)
    print(f"CSV salvo: {caminho}")
    return caminho


def enviar_para_gcs(caminho_local, bucket_nome, projeto):
    """Envia o CSV para o bucket do Cloud Storage e devolve o endereço gs://."""
    from google.cloud import storage  # só importa quando for usar a nuvem

    cliente = storage.Client(project=projeto)
    bucket = cliente.bucket(bucket_nome)
    destino = f"brutos/{Path(caminho_local).name}"
    bucket.blob(destino).upload_from_filename(str(caminho_local))

    uri = f"gs://{bucket_nome}/{destino}"
    print(f"Enviado para o Cloud Storage: {uri}")
    return uri


def carregar_no_bigquery(uri, projeto, dataset, tabela):
    """Carrega o CSV do Cloud Storage em uma tabela do BigQuery.

    WRITE_TRUNCATE substitui a tabela inteira a cada execução:
    assim o pipeline pode rodar todo dia sem duplicar linhas.
    """
    from google.cloud import bigquery

    cliente = bigquery.Client(project=projeto)
    tabela_id = f"{projeto}.{dataset}.{tabela}"

    configuracao = bigquery.LoadJobConfig(
        source_format=bigquery.SourceFormat.CSV,
        skip_leading_rows=1,
        autodetect=True,
        write_disposition=bigquery.WriteDisposition.WRITE_TRUNCATE,
    )

    job = cliente.load_table_from_uri(uri, tabela_id, job_config=configuracao)
    job.result()  # espera a carga terminar

    linhas = cliente.get_table(tabela_id).num_rows
    print(f"BigQuery: {tabela_id} com {linhas} linhas")
    return linhas
