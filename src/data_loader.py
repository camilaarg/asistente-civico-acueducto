"""
data_loader.py
--------------
FASE 1 del pipeline: carga del CSV historico real y diagnostico de calidad.

El dataset real (datos.gov.co, Manizales-Villamaria) es AGREGADO: cada fila es
un (anio, mes, clase_servicio) con numero de suscriptores, m3 totales y promedio
por suscriptor. No contiene individuos. Esta caracteristica es la que justifica
la posterior ingenieria de caracteristicas sinteticas (Fase 2).

Base teorica: analisis exploratorio de datos (EDA, Tukey, 1977) y data profiling.
"""
from __future__ import annotations
import pandas as pd
from . import config


# Mapeo de cada CLASE_SERVICIO real a (tipo_usuario, estrato).
# estrato = None cuando la clase no es residencial.
def mapear_clase(clase: str) -> tuple[str, int | None]:
    """Traduce la etiqueta cruda CLASE_SERVICIO a (tipo_usuario, estrato)."""
    c = clase.upper().strip()
    if "ESTRATO" in c:
        # Extrae el digito de estrato (1..6)
        for d in "123456":
            if d in c:
                tipo = "residencial_rural" if "RURAL" in c else "residencial"
                return tipo, int(d)
    if "COMERCIAL" in c:
        return "comercial", None
    if "INDUSTRIAL" in c:
        return "industrial", None
    if "OFICIAL" in c:
        return "oficial", None
    if "ESPECIAL" in c:
        return "especial", None
    if "CONTRUCTOR" in c or "CONSTRUCTOR" in c:
        return "constructor", None
    return "otro", None


def cargar_csv_real(ruta=None) -> pd.DataFrame:
    """
    Carga el CSV historico real. Maneja el separador de miles (comas dentro de
    comillas) que trae el archivo original de datos.gov.co.
    """
    ruta = ruta or (config.RAW_DIR / config.RAW_CSV_NAME)
    df = pd.read_csv(ruta, thousands=",")
    df.columns = [c.strip().upper() for c in df.columns]
    # Tipado explicito (trazabilidad)
    df["AÑO"] = df["AÑO"].astype(int)
    df["MES"] = df["MES"].astype(int)
    df["SUSCRIPTORES"] = df["SUSCRIPTORES"].astype(int)
    df["M3"] = df["M3"].astype(int)
    df["PROMEDIO"] = df["PROMEDIO"].astype(float)
    # Variables derivadas de mapeo (no sinteticas: son reglas de etiquetado)
    df[["TIPO_USUARIO", "ESTRATO"]] = df["CLASE_SERVICIO"].apply(
        lambda x: pd.Series(mapear_clase(x))
    )
    return df


def diagnosticar_calidad(df: pd.DataFrame) -> dict:
    """
    Diagnostico de calidad reproducible. Devuelve un dict con las metricas que
    se reportan en el TFM (completitud, duplicados, rango temporal, etc.).
    """
    diag = {
        "n_filas": int(len(df)),
        "n_columnas": int(df.shape[1]),
        "columnas": list(df.columns),
        "nulos_por_columna": df.isnull().sum().to_dict(),
        "n_duplicados": int(df.duplicated().sum()),
        "anios": sorted(df["AÑO"].unique().tolist()),
        "meses": sorted(df["MES"].unique().tolist()),
        "n_clases_servicio": int(df["CLASE_SERVICIO"].nunique()),
        "clases_servicio": sorted(df["CLASE_SERVICIO"].unique().tolist()),
        "consumo_promedio_global_m3": round(float(df["PROMEDIO"].mean()), 2),
        "suscriptores_total_ultimo_anio": int(
            df[df["AÑO"] == df["AÑO"].max()]["SUSCRIPTORES"].sum()
        ),
        "granularidad": "agregada (anio x mes x clase_servicio); NO individual",
    }
    return diag


def promedios_reales_por_clase(df: pd.DataFrame, anio: int) -> pd.DataFrame:
    """
    Extrae la serie de PROMEDIO real (m3/suscriptor) por (clase, mes) para un
    anio dado. Esta serie es el ANCLA sobre la que se simulan los individuos:
    garantiza coherencia entre el dato sintetico y el dato real agregado.
    """
    sub = df[(df["AÑO"] == anio) & (df["CLASE_SERVICIO"].isin(config.CLASES_INCLUIDAS))]
    pivot = sub.pivot_table(index="CLASE_SERVICIO", columns="MES",
                            values="PROMEDIO", aggfunc="mean")
    return pivot


if __name__ == "__main__":
    import json
    df = cargar_csv_real()
    diag = diagnosticar_calidad(df)
    print(json.dumps(diag, indent=2, ensure_ascii=False, default=str))
