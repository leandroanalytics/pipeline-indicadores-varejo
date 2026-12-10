"""
Testes das etapas de conversão, validação e tratamento.
Usam dados de exemplo no mesmo formato das APIs, então rodam sem internet.

Como rodar:  python -m pytest
"""

import pandas as pd
import pytest

from src.extrair import converter_serie_bcb, converter_varejo_ibge
from src.tratar import montar_tabela_mensal
from src.validar import validar_lote

# Exemplo no formato do Banco Central
JSON_BCB = [
    {"data": "01/01/2025", "valor": "0.16"},
    {"data": "01/02/2025", "valor": "1.31"},
]

# Exemplo no formato do SIDRA: a primeira linha é o cabeçalho
JSON_SIDRA = [
    {"D2C": "Mês (Código)", "V": "Valor"},
    {"D2C": "202501", "V": "100.5"},
    {"D2C": "202502", "V": "..."},
]


def test_converter_serie_bcb():
    df = converter_serie_bcb(JSON_BCB, 433)
    assert len(df) == 2
    assert df["valor"].tolist() == [0.16, 1.31]
    assert df["data"].iloc[1] == pd.Timestamp("2025-02-01")


def test_converter_varejo_ibge_trata_valor_indisponivel():
    df = converter_varejo_ibge(JSON_SIDRA)
    assert len(df) == 2
    assert df["indice_varejo"].iloc[0] == 100.5
    assert pd.isna(df["indice_varejo"].iloc[1])  # "..." virou vazio


def test_validar_aprova_lote_bom():
    df = converter_serie_bcb(JSON_BCB, 433)
    assert validar_lote(df, "ipca", "valor", minimo=-3, maximo=5)


def test_validar_reprova_datas_repetidas():
    df = converter_serie_bcb(JSON_BCB + JSON_BCB, 433)
    with pytest.raises(ValueError, match="datas repetidas"):
        validar_lote(df, "ipca", "valor", minimo=-3, maximo=5)


def test_validar_reprova_valor_vazio():
    df = converter_varejo_ibge(JSON_SIDRA)
    with pytest.raises(ValueError, match="valores vazios"):
        validar_lote(df, "varejo", "indice_varejo", minimo=30, maximo=300)


def test_validar_reprova_lote_vazio():
    df = pd.DataFrame({"data": [], "valor": []})
    with pytest.raises(ValueError, match="vazia"):
        validar_lote(df, "selic", "valor", minimo=0, maximo=30)


def test_tabela_mensal():
    meses = pd.date_range("2024-01-01", "2025-03-01", freq="MS")  # 15 meses

    # Selic diária: dois valores no mês; deve ficar o último
    selic = pd.DataFrame({
        "data": [d for m in meses for d in (m, m + pd.Timedelta(days=10))],
        "valor": [v for _ in meses for v in (10.0, 10.5)],
    })
    ipca = pd.DataFrame({"data": meses, "valor": 0.4})
    varejo = pd.DataFrame({"data": meses, "indice_varejo": range(100, 115)})

    tabela = montar_tabela_mensal(selic, ipca, varejo)

    assert len(tabela) == 15
    assert (tabela["selic_meta"] == 10.5).all()
    # jan/2025 tem índice 112 e jan/2024 tem 100: alta de 12%
    jan_2025 = tabela[tabela["mes"] == "2025-01-01"].iloc[0]
    assert jan_2025["var_varejo_12m"] == 12.0
