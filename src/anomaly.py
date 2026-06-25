"""
anomaly.py
----------
FASE 3 (analitica): calculo de indicadores de consumo y deteccion de anomalias.

Se usa una REGLA INTERPRETABLE como mecanismo principal:
    posible_fuga = True  si  consumo_mes > (1 + UMBRAL_FUGA) * promedio_historico
y, como senal complementaria, un z-score sobre los ultimos meses.

Por que una regla interpretable y no un modelo de ML complejo: en un piloto del
sector publico la TRAZABILIDAD y la EXPLICABILIDAD priman sobre la sofisticacion.
El ciudadano (y el evaluador) deben poder entender por que se emitio una alerta.
Esto se alinea con las recomendaciones de transparencia y auditabilidad para
chatbots publicos (Papadopoulos et al., 2025).
"""
from __future__ import annotations
import numpy as np
import pandas as pd
from . import config


def calcular_indicadores(df_consumo: pd.DataFrame) -> pd.DataFrame:
    """
    Agrega a cada fila (usuario-periodo):
      - consumo_promedio_historico: media de los meses ANTERIORES del usuario.
      - variacion_porcentual: (consumo - promedio) / promedio * 100.
      - zscore: z-score del consumo respecto a la ventana movil previa.
      - posible_fuga: regla de umbral (booleana, trazable).
    Calculo causal: solo usa meses previos, evitando fuga de informacion futura.
    """
    df = df_consumo.sort_values(["usuario_id", "anio", "mes"]).copy()
    proms, variaciones, zscores, fugas = [], [], [], []

    for _, g in df.groupby("usuario_id", sort=False):
        consumos = g["consumo_m3"].to_numpy()
        for i in range(len(consumos)):
            previos = consumos[:i]
            if len(previos) == 0:
                prom = consumos[i]            # primer mes: sin historico, usa si mismo
                var = 0.0
                z = 0.0
                fuga = False
            else:
                prom = float(np.mean(previos))
                var = (consumos[i] - prom) / prom * 100 if prom > 0 else 0.0
                # z-score sobre ventana movil de los ultimos VENTANA_ZSCORE meses
                ventana = previos[-config.VENTANA_ZSCORE:]
                sd = float(np.std(ventana)) if len(ventana) > 1 else 0.0
                z = (consumos[i] - float(np.mean(ventana))) / sd if sd > 0 else 0.0
                # Solo se emite alerta si hay suficiente historial (baseline estable).
                supera_umbral = consumos[i] > (1 + config.UMBRAL_FUGA) * prom
                fuga = supera_umbral and (len(previos) >= config.MIN_MESES_HISTORICO)
            proms.append(round(prom, 2))
            variaciones.append(round(var, 1))
            zscores.append(round(z, 2))
            fugas.append(bool(fuga))

    df["consumo_promedio_historico"] = proms
    df["variacion_porcentual"] = variaciones
    df["zscore"] = zscores
    df["posible_fuga"] = fugas
    return df


def evaluar_deteccion(df_indicadores: pd.DataFrame) -> dict:
    """
    Compara la deteccion de la regla contra la etiqueta ground-truth
    (_fuga_inyectada) para reportar precision/recall en el TFM.
    """
    if "_fuga_inyectada" not in df_indicadores.columns:
        return {}
    y_true = df_indicadores["_fuga_inyectada"].astype(bool)
    y_pred = df_indicadores["posible_fuga"].astype(bool)
    tp = int((y_true & y_pred).sum())
    fp = int((~y_true & y_pred).sum())
    fn = int((y_true & ~y_pred).sum())
    tn = int((~y_true & ~y_pred).sum())
    precision = tp / (tp + fp) if (tp + fp) else 0.0
    recall = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) else 0.0
    return {
        "verdaderos_positivos": tp, "falsos_positivos": fp,
        "falsos_negativos": fn, "verdaderos_negativos": tn,
        "precision": round(precision, 3), "recall": round(recall, 3),
        "f1": round(f1, 3),
    }
