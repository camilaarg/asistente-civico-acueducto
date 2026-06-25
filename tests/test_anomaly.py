"""
test_anomaly.py
---------------
Pruebas de la logica de deteccion de anomalias. Valida que la regla de umbral
funciona como se documenta y que la evaluacion contra ground-truth es coherente.
"""
import numpy as np
import pandas as pd
import pytest
from src import config
from src.anomaly import calcular_indicadores, evaluar_deteccion


def _serie(usuario, consumos):
    return pd.DataFrame({
        "usuario_id": usuario,
        "anio": 2021,
        "mes": list(range(1, len(consumos) + 1)),
        "consumo_m3": consumos,
    })


def test_no_fuga_consumo_estable():
    # Consumo plano: nunca debe marcar fuga.
    df = _serie("U1", [10, 10, 10, 10, 10, 10])
    out = calcular_indicadores(df)
    assert out["posible_fuga"].sum() == 0


def test_detecta_fuga_pico_claro():
    # Baseline estable y un pico del doble en el mes 6: debe marcar fuga.
    df = _serie("U1", [10, 10, 10, 10, 10, 25])
    out = calcular_indicadores(df)
    assert bool(out.iloc[-1]["posible_fuga"]) is True
    assert out.iloc[-1]["variacion_porcentual"] > config.UMBRAL_FUGA * 100


def test_no_marca_fuga_sin_historico_suficiente():
    # Pico en el mes 2 (sin historial minimo): NO debe marcar fuga.
    df = _serie("U1", [10, 30])
    out = calcular_indicadores(df)
    assert bool(out.iloc[-1]["posible_fuga"]) is False


def test_evaluacion_groundtruth_perfecta():
    df = _serie("U1", [10, 10, 10, 10, 10, 30])
    df["_fuga_inyectada"] = [False, False, False, False, False, True]
    out = calcular_indicadores(df)
    metrics = evaluar_deteccion(out)
    assert metrics["recall"] == 1.0
    assert metrics["verdaderos_positivos"] == 1
