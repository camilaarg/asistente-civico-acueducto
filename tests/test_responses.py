"""
test_responses.py
-----------------
Pruebas de coherencia de las respuestas del asistente. Verifican que las
salidas son consistentes con los datos consultados y que las respuestas de pago
incluyen siempre la etiqueta de simulacion (transparencia / privacidad).

Requiere que el pipeline se haya ejecutado (datasets en data/processed).
"""
import pandas as pd
import pytest
from src import config
from src.bot import AsistenteCivico
from src.services import RepositorioDatos


@pytest.fixture(scope="module")
def bot():
    return AsistenteCivico(RepositorioDatos())


@pytest.fixture(scope="module")
def facturas():
    return pd.read_csv(config.PROCESSED_DIR / "facturas.csv")


def test_saludo_amigable(bot):
    out = bot.responder("hola")
    assert out["intencion"] == "saludo"
    assert "asistente" in out["respuesta"].lower()


def test_consumo_menciona_m3(bot):
    out = bot.responder("¿cuánto consumí?")
    assert out["intencion"] == "consumo"
    assert "m³" in out["respuesta"]


def test_pago_incluye_etiqueta_simulado(bot, facturas):
    # Elegir un usuario con factura pendiente para forzar el flujo de pago.
    uid = facturas[facturas.estado_factura == "pendiente"].usuario_id.iloc[0]
    contrato = bot.repo.usuarios.set_index("usuario_id").loc[uid, "contrato_id"]
    out = bot.responder("quiero pagar", contrato)
    assert out["intencion"] == "pago"
    assert config.ETIQUETA_SIMULADO in out["respuesta"]
    assert "pago-simulado" in out["respuesta"]


def test_reporte_genera_numero_caso(bot):
    out = bot.responder("no tengo agua")
    assert out["intencion"] == "reporte_falla"
    assert out["datos"]["reporte_falla_id"].startswith("R")
    assert out["datos"]["estado_reporte"] == "registrado"


def test_fallback_orienta(bot):
    out = bot.responder("qwerty zxcvb")
    assert out["intencion"] == "fallback"
    assert "ayuda" in out["respuesta"].lower()


def test_respuesta_consumo_coincide_con_dato(bot):
    """La cifra de la respuesta debe coincidir con el dato del repositorio."""
    u = bot.repo.usuario_demo()
    c = bot.repo.consumo_actual(u["usuario_id"])
    out = bot.responder("mi consumo", u["contrato_id"])
    assert f"{c['consumo_m3']:.0f} m³" in out["respuesta"]
