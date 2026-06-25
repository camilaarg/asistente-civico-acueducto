"""
pipeline.py
-----------
Orquestador end-to-end de la preparacion de datos (Fases 1-3).

Ejecuta:  cargar real -> diagnosticar -> generar sintetico -> calcular
indicadores/anomalias -> diccionario de datos -> exportar CSV + JSON.

Uso:
    python -m src.pipeline
Genera en data/processed/: usuarios.csv, consumo.csv, facturas.csv,
reportes.csv, diccionario_datos.csv, diagnostico_calidad.json,
evaluacion_anomalias.json.
"""
from __future__ import annotations
import json
from . import config
from .data_loader import cargar_csv_real, diagnosticar_calidad
from .synthetic_generator import construir_datasets_sinteticos
from .anomaly import calcular_indicadores, evaluar_deteccion
from .data_dictionary import construir_diccionario


def ejecutar_pipeline(verbose: bool = True) -> dict:
    config.PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    # FASE 1 -----------------------------------------------------------------
    df_real = cargar_csv_real()
    diag = diagnosticar_calidad(df_real)
    (config.PROCESSED_DIR / "diagnostico_calidad.json").write_text(
        json.dumps(diag, indent=2, ensure_ascii=False, default=str), encoding="utf-8")

    # FASE 2 -----------------------------------------------------------------
    ds = construir_datasets_sinteticos(df_real)

    # FASE 3 -----------------------------------------------------------------
    ds["consumo"] = calcular_indicadores(ds["consumo"])
    eval_anom = evaluar_deteccion(ds["consumo"])
    (config.PROCESSED_DIR / "evaluacion_anomalias.json").write_text(
        json.dumps(eval_anom, indent=2, ensure_ascii=False), encoding="utf-8")

    # Diccionario de datos ---------------------------------------------------
    diccionario = construir_diccionario()

    # Exportacion ------------------------------------------------------------
    ds["usuarios"].to_csv(config.PROCESSED_DIR / "usuarios.csv", index=False)
    # se exporta consumo sin la columna interna de ground-truth para el dataset publico
    consumo_publico = ds["consumo"].drop(columns=["_fuga_inyectada"])
    consumo_publico.to_csv(config.PROCESSED_DIR / "consumo.csv", index=False)
    # version con ground-truth para reproducir la evaluacion de anomalias
    ds["consumo"].to_csv(config.PROCESSED_DIR / "consumo_con_groundtruth.csv", index=False)
    ds["facturas"].to_csv(config.PROCESSED_DIR / "facturas.csv", index=False)
    ds["reportes"].to_csv(config.PROCESSED_DIR / "reportes.csv", index=False)
    diccionario.to_csv(config.PROCESSED_DIR / "diccionario_datos.csv", index=False)

    if verbose:
        print("== PIPELINE COMPLETADO ==")
        print(f"Usuarios:  {len(ds['usuarios'])}")
        print(f"Consumo:   {len(ds['consumo'])} filas (usuario-mes)")
        print(f"Facturas:  {len(ds['facturas'])}")
        print(f"Reportes:  {len(ds['reportes'])} (semilla)")
        print(f"Fugas detectadas: {int(ds['consumo']['posible_fuga'].sum())}")
        print(f"Evaluacion regla anomalia: {eval_anom}")
        print(f"Archivos en: {config.PROCESSED_DIR}")

    return {"diagnostico": diag, "evaluacion_anomalias": eval_anom}


if __name__ == "__main__":
    ejecutar_pipeline()
