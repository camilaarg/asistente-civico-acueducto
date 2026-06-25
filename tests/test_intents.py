"""
test_intents.py
---------------
Pruebas del clasificador de intenciones basado en reglas. Verifica que cada
intencion del piloto se reconoce a partir de mensajes representativos.
"""
import pytest
from src.intents import clasificar


@pytest.mark.parametrize("mensaje,esperada", [
    ("Hola, buenas tardes", "saludo"),
    ("¿Cuánto consumí este mes?", "consumo"),
    ("Muéstrame mi histórico", "historico"),
    ("¿Cuál fue mi variación frente al mes pasado?", "variacion"),
    ("¿Tengo factura pendiente?", "factura"),
    ("Quiero pagar mi recibo", "pago"),
    ("¿Por qué subió mi consumo?", "fuga"),
    ("No tengo agua en mi casa", "reporte_falla"),
    ("¿Qué puedes hacer? ayuda", "ayuda"),
    ("asdfghjkl", "fallback"),
])
def test_clasificacion(mensaje, esperada):
    assert clasificar(mensaje) == esperada


def test_robustez_sin_tildes_y_mayusculas():
    assert clasificar("CUANTO CONSUMI") == "consumo"
    assert clasificar("no hay agua") == "reporte_falla"
