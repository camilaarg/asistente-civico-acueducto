"""
synthetic_generator.py
----------------------
FASE 2 del pipeline: ingenieria de caracteristicas sinteticas.

Convierte el dataset AGREGADO real en un dataset INDIVIDUALIZADO coherente.
Cada usuario ficticio se ancla al PROMEDIO real (m3/suscriptor) de su clase de
servicio y mes; su consumo mensual se genera como ruido gaussiano controlado
alrededor de ese ancla. Asi, al agregar los individuos sinteticos se recupera
aproximadamente el comportamiento real -> coherencia verificable.

Entidades generadas: usuarios, contratos, consumo mensual, facturas,
estados de pago, enlaces de pago simulados, reportes de falla (semilla).

Base teorica: generacion de datos sinteticos (synthetic data generation) e
imputacion controlada cuando el dato real es agregado y no individual
(Rubin, 1993; Drechsler, 2011). Privacidad desde el diseno (Cavoukian, 2011):
ningun dato corresponde a una persona real identificable.
"""
from __future__ import annotations
import numpy as np
import pandas as pd
from . import config
from .data_loader import mapear_clase, promedios_reales_por_clase


# ---------------------------------------------------------------------------
# Utilidades de identificadores ficticios (genericos, NO personales)
# ---------------------------------------------------------------------------
def _nombre_generico(i: int) -> str:
    """Nombre ficticio generico, no asociable a persona real."""
    return f"Usuario Demo {i:04d}"


def _periodo(anio: int, mes: int) -> str:
    return f"{anio}-{mes:02d}"


def _tarifa_m3(tipo_usuario: str, estrato) -> int:
    if tipo_usuario.startswith("residencial") and estrato in config.TARIFA_POR_ESTRATO:
        return config.TARIFA_POR_ESTRATO[int(estrato)]
    return config.TARIFA_NO_RESIDENCIAL.get(tipo_usuario, 4000)


# ---------------------------------------------------------------------------
# Generacion de usuarios + contratos
# ---------------------------------------------------------------------------
def generar_usuarios(df_real: pd.DataFrame, rng: np.random.Generator) -> pd.DataFrame:
    """Crea N usuarios ficticios por cada clase incluida, con contrato asociado."""
    filas = []
    contador = 1
    for clase in config.CLASES_INCLUIDAS:
        tipo, estrato = mapear_clase(clase)
        for _ in range(config.N_USUARIOS_POR_CLASE):
            uid = f"U{contador:05d}"
            contrato = f"C{rng.integers(10_000_000, 99_999_999)}"
            filas.append({
                "usuario_id": uid,
                "contrato_id": contrato,
                "nombre_usuario": _nombre_generico(contador),
                "clase_servicio": clase,
                "tipo_usuario": tipo,
                "estrato": estrato if estrato is not None else pd.NA,
            })
            contador += 1
    return pd.DataFrame(filas)


# ---------------------------------------------------------------------------
# Generacion del consumo mensual individual anclado al promedio real
# ---------------------------------------------------------------------------
def generar_consumo(df_usuarios: pd.DataFrame, df_real: pd.DataFrame,
                    rng: np.random.Generator) -> pd.DataFrame:
    """
    Para cada usuario y cada mes de la ventana historica, genera consumo_m3
    como N(promedio_real_clase_mes, (SIGMA_REL*promedio)^2), recortado a >=0.
    Inyecta una anomalia (posible fuga) en un mes aleatorio para una fraccion
    PROP_USUARIOS_CON_FUGA de los usuarios, de forma trazable.
    """
    pivot = promedios_reales_por_clase(df_real, config.ANIO_HISTORICO)
    filas = []

    # Selecciona deterministicamente que usuarios tendran fuga inyectada
    n_usuarios = len(df_usuarios)
    n_fuga = int(round(n_usuarios * config.PROP_USUARIOS_CON_FUGA))
    idx_fuga = set(rng.choice(df_usuarios.index.values, size=n_fuga, replace=False).tolist())

    for idx, u in df_usuarios.iterrows():
        clase = u["clase_servicio"]
        mes_inyeccion = int(rng.integers(min(config.MESES_HISTORICO),
                                         max(config.MESES_HISTORICO) + 1)) if idx in idx_fuga else None
        for mes in config.MESES_HISTORICO:
            media = float(pivot.loc[clase, mes]) if (clase in pivot.index and mes in pivot.columns) else 15.0
            sigma = max(config.SIGMA_REL * media, 1.0)
            consumo = float(rng.normal(media, sigma))
            consumo = max(consumo, 0.5)
            fuga_inyectada = False
            if mes_inyeccion is not None and mes == mes_inyeccion:
                consumo *= float(rng.uniform(config.FACTOR_FUGA_MIN, config.FACTOR_FUGA_MAX))
                fuga_inyectada = True
            filas.append({
                "usuario_id": u["usuario_id"],
                "periodo": _periodo(config.ANIO_HISTORICO, mes),
                "anio": config.ANIO_HISTORICO,
                "mes": mes,
                "consumo_m3": round(consumo, 2),
                "_fuga_inyectada": fuga_inyectada,  # etiqueta interna (ground truth)
            })
    return pd.DataFrame(filas)


# ---------------------------------------------------------------------------
# Generacion de facturas + estados de pago + enlaces simulados
# ---------------------------------------------------------------------------
def generar_facturas(df_usuarios: pd.DataFrame, df_consumo: pd.DataFrame,
                     rng: np.random.Generator) -> pd.DataFrame:
    """Una factura por usuario-periodo. Valor = cargo fijo + consumo*tarifa."""
    u_meta = df_usuarios.set_index("usuario_id")[["tipo_usuario", "estrato"]].to_dict("index")
    filas = []
    for _, r in df_consumo.iterrows():
        meta = u_meta[r["usuario_id"]]
        tarifa = _tarifa_m3(meta["tipo_usuario"], meta["estrato"])
        valor = config.CARGO_FIJO + r["consumo_m3"] * tarifa
        # Solo el ultimo mes (mes actual) puede estar pendiente; meses previos pagados.
        if r["mes"] == config.MES_ACTUAL:
            estado = "pendiente" if rng.random() < config.PROB_FACTURA_PENDIENTE else "pagada"
        else:
            estado = "pagada"
        anio, mes = r["anio"], r["mes"]
        fecha_emision = f"{anio}-{mes:02d}-05"
        venc_mes = mes % 12 + 1
        venc_anio = anio + (1 if venc_mes == 1 else 0)
        fecha_venc = f"{venc_anio}-{venc_mes:02d}-05"
        factura_id = f"F{r['usuario_id'][1:]}{anio}{mes:02d}"
        enlace = (config.PREFIJO_PAGO_SIMULADO + factura_id) if estado == "pendiente" else ""
        filas.append({
            "factura_id": factura_id,
            "usuario_id": r["usuario_id"],
            "periodo": r["periodo"],
            "consumo_m3": r["consumo_m3"],
            "valor_factura": int(round(valor)),
            "estado_factura": estado,
            "fecha_emision": fecha_emision,
            "fecha_vencimiento": fecha_venc,
            "enlace_pago_simulado": enlace,
        })
    return pd.DataFrame(filas)


# ---------------------------------------------------------------------------
# Reportes de falla (semilla inicial; el bot agrega nuevos en runtime)
# ---------------------------------------------------------------------------
def generar_reportes_semilla(df_usuarios: pd.DataFrame,
                             rng: np.random.Generator) -> pd.DataFrame:
    """Genera unos reportes de falla iniciales para poblar el historico."""
    tipos = ["sin_servicio", "baja_presion", "fuga_via_publica", "agua_turbia", "otro"]
    estados = ["registrado", "en_gestion", "resuelto"]
    filas = []
    muestra = df_usuarios.sample(n=min(6, len(df_usuarios)), random_state=config.SEED)
    for i, (_, u) in enumerate(muestra.iterrows(), start=1):
        filas.append({
            "reporte_falla_id": f"R{i:05d}",
            "usuario_id": u["usuario_id"],
            "tipo_reporte": tipos[rng.integers(0, len(tipos))],
            "estado_reporte": estados[rng.integers(0, len(estados))],
            "fecha_reporte": f"{config.ANIO_HISTORICO}-{config.MES_ACTUAL:02d}-10",
            "descripcion": "Reporte semilla generado para el piloto.",
        })
    return pd.DataFrame(filas)


# ---------------------------------------------------------------------------
# Orquestador de la fase sintetica
# ---------------------------------------------------------------------------
def construir_datasets_sinteticos(df_real: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Ejecuta toda la Fase 2 con una unica semilla. Devuelve los DataFrames."""
    rng = np.random.default_rng(config.SEED)
    usuarios = generar_usuarios(df_real, rng)
    consumo = generar_consumo(usuarios, df_real, rng)
    facturas = generar_facturas(usuarios, consumo, rng)
    reportes = generar_reportes_semilla(usuarios, rng)
    return {
        "usuarios": usuarios,
        "consumo": consumo,
        "facturas": facturas,
        "reportes": reportes,
    }
