"""
data_dictionary.py
------------------
Construye el DICCIONARIO DE DATOS del piloto: para cada variable documenta su
tipo, su ORIGEN (real / derivada / sintetica) y su regla de generacion.

Es el instrumento clave de trazabilidad metodologica exigido por el TFM y por el
principio de privacidad desde el diseno: deja explicito que ninguna variable
sensible proviene de una persona real.
"""
from __future__ import annotations
import pandas as pd

# (columna, dataset, tipo, origen, descripcion, regla)
_DICCIONARIO = [
    ("AÑO", "real_agregado", "int", "real", "Anio del registro agregado", "Fuente datos.gov.co"),
    ("MES", "real_agregado", "int", "real", "Mes del registro agregado", "Fuente datos.gov.co"),
    ("CLASE_SERVICIO", "real_agregado", "str", "real", "Categoria de servicio/estrato", "Fuente datos.gov.co"),
    ("SUSCRIPTORES", "real_agregado", "int", "real", "N de suscriptores de la clase", "Fuente datos.gov.co"),
    ("M3", "real_agregado", "int", "real", "Consumo total en m3 de la clase", "Fuente datos.gov.co"),
    ("PROMEDIO", "real_agregado", "float", "real", "m3 por suscriptor (M3/SUSCRIPTORES)", "Fuente datos.gov.co"),
    ("TIPO_USUARIO", "real_agregado", "str", "derivada", "Tipo derivado de CLASE_SERVICIO", "mapear_clase()"),
    ("ESTRATO", "real_agregado", "int", "derivada", "Estrato derivado de CLASE_SERVICIO", "mapear_clase()"),

    ("usuario_id", "usuarios", "str", "sintetica", "Identificador ficticio de usuario", "Secuencial U#####"),
    ("contrato_id", "usuarios", "str", "sintetica", "N de contrato ficticio", "Aleatorio 8 digitos (semilla fija)"),
    ("nombre_usuario", "usuarios", "str", "sintetica", "Nombre generico no personal", "'Usuario Demo ####'"),
    ("clase_servicio", "usuarios", "str", "derivada", "Clase real a la que se ancla el usuario", "De CLASES_INCLUIDAS"),
    ("tipo_usuario", "usuarios", "str", "derivada", "Tipo de usuario", "mapear_clase()"),
    ("estrato", "usuarios", "int", "derivada", "Estrato del usuario", "mapear_clase()"),

    ("periodo", "consumo", "str", "sintetica", "Periodo YYYY-MM", "ANIO_HISTORICO + mes"),
    ("consumo_m3", "consumo", "float", "sintetica", "Consumo mensual individual simulado", "N(PROMEDIO_real, (0.18*media)^2)"),
    ("consumo_promedio_historico", "consumo", "float", "derivada", "Media de meses previos del usuario", "media causal previa"),
    ("variacion_porcentual", "consumo", "float", "derivada", "Variacion vs promedio historico", "(c-prom)/prom*100"),
    ("zscore", "consumo", "float", "derivada", "z-score vs ventana movil previa", "(c-media_v)/sd_v"),
    ("posible_fuga", "consumo", "bool", "derivada", "Alerta de posible fuga", "c > 1.40*promedio_historico"),

    ("factura_id", "facturas", "str", "sintetica", "Identificador de factura", "F+usuario+periodo"),
    ("valor_factura", "facturas", "int", "sintetica", "Valor simulado en COP", "cargo_fijo + consumo*tarifa"),
    ("estado_factura", "facturas", "str", "sintetica", "pagada / pendiente", "Bernoulli(0.45) en mes actual"),
    ("fecha_emision", "facturas", "str", "sintetica", "Fecha de emision simulada", "dia 05 del periodo"),
    ("fecha_vencimiento", "facturas", "str", "sintetica", "Fecha de vencimiento simulada", "dia 05 del mes siguiente"),
    ("enlace_pago_simulado", "facturas", "str", "sintetica", "URL de pago FICTICIA", "prefijo .local + factura_id"),

    ("reporte_falla_id", "reportes", "str", "sintetica", "Identificador de reporte", "Secuencial R#####"),
    ("tipo_reporte", "reportes", "str", "sintetica", "Tipo de falla reportada", "Catalogo fijo"),
    ("estado_reporte", "reportes", "str", "sintetica", "Estado de gestion", "registrado/en_gestion/resuelto"),
]


def construir_diccionario() -> pd.DataFrame:
    return pd.DataFrame(_DICCIONARIO, columns=[
        "columna", "dataset", "tipo_dato", "origen", "descripcion", "regla_generacion"
    ])
