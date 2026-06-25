"""
config.py
---------
Configuracion central del prototipo. TODO lo que afecta la reproducibilidad del
experimento (semilla, numero de usuarios por clase, umbrales, tarifas) vive aqui,
en un solo lugar, para garantizar trazabilidad metodologica.

Base teorica: reproducibilidad computacional. Fijar una semilla unica permite que
cualquier evaluador regenere exactamente el mismo dataset sintetico, condicion
necesaria para que un piloto experimental sea defendible (Peng, 2011).
"""
from pathlib import Path

# --- Rutas del proyecto -----------------------------------------------------
ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"
RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"
DOCS_DIR = ROOT_DIR / "docs"
LOGS_DIR = ROOT_DIR / "logs"

# Nombre del CSV historico real (fuente: datos.gov.co, dataset wfdz-jbgc).
RAW_CSV_NAME = "HISTORICO_CONSUMO_ACUEDUCTO.csv"

# --- Reproducibilidad -------------------------------------------------------
SEED = 42  # semilla unica para numpy

# --- Parametros de la simulacion --------------------------------------------
# Numero de usuarios ficticios a generar POR cada clase de servicio incluida.
N_USUARIOS_POR_CLASE = 8
# Anio del dataset real que se usa como ventana de historico (12 meses).
ANIO_HISTORICO = 2021
MESES_HISTORICO = list(range(1, 13))  # enero..diciembre
# El ultimo mes de la ventana se considera el "mes actual" para el bot.
MES_ACTUAL = 12

# Desviacion individual: cada usuario varia respecto al promedio real de su clase.
# sigma = SIGMA_REL * promedio_real_del_mes  (ruido gaussiano controlado).
SIGMA_REL = 0.12

# Inyeccion controlada de anomalias (posibles fugas) para poder validarlas.
PROP_USUARIOS_CON_FUGA = 0.18      # ~18% de usuarios tendran un mes anomalo
FACTOR_FUGA_MIN = 1.6              # el mes anomalo multiplica el consumo x1.6
FACTOR_FUGA_MAX = 2.8             #                                ... a x2.8

# --- Tarifas simuladas (COP) ------------------------------------------------
# Cargo fijo + cargo por m3 segun estrato/tipo. Valores ILUSTRATIVOS del piloto.
CARGO_FIJO = 8000
TARIFA_POR_ESTRATO = {1: 1200, 2: 1600, 3: 2300, 4: 3100, 5: 4200, 6: 5500}
TARIFA_NO_RESIDENCIAL = {"comercial": 4800, "industrial": 6200,
                         "oficial": 3500, "especial": 3000, "constructor": 5000}

# Probabilidad de que una factura quede en estado 'pendiente' (vs 'pagada').
PROB_FACTURA_PENDIENTE = 0.45

# --- Regla de anomalia (interpretable y trazable) ---------------------------
UMBRAL_FUGA = 0.40       # +40% sobre el promedio historico => posible_fuga = True
MIN_MESES_HISTORICO = 3  # minimo de meses previos para poder emitir alerta de fuga
VENTANA_ZSCORE = 3       # meses para el z-score opcional
ZSCORE_ALERTA = 2.0      # z-score por encima del cual se marca atipico

# --- Marca de simulacion (privacidad desde el diseno) -----------------------
PREFIJO_PAGO_SIMULADO = "https://pago-simulado.tfm-acueducto.local/checkout/"
ETIQUETA_SIMULADO = "[PILOTO ACADEMICO - DATOS SIMULADOS, SIN VALIDEZ REAL]"

# --- Clases de servicio del dataset real que se incluyen en el piloto -------
# Se priorizan las clases residenciales urbanas (foco ciudadano del TFM),
# pero el mapeo soporta todas las clases presentes en el CSV.
CLASES_INCLUIDAS = [
    "ESTRATO 1", "ESTRATO 2", "ESTRATO 3",
    "ESTRATO 4", "ESTRATO 5", "ESTRATO 6",
    "COMERCIAL",
]
