"""
intents.py
----------
Clasificador de intenciones basado en REGLAS (palabras clave + expresiones).

Se elige un enfoque por reglas en lugar de un modelo entrenado porque:
1. Es TRAZABLE: se puede explicar exactamente por que un mensaje se clasifico
   en una intencion (requisito de auditabilidad en el sector publico).
2. No requiere credenciales ni servicios externos: el piloto corre 100% local.
3. Es suficiente para el conjunto acotado de 10 intenciones del piloto.

En trabajo futuro podria sustituirse por un modelo de NLU o un LLM con
function-calling, manteniendo esta misma interfaz (clasificar -> str).

Intenciones cubiertas:
  saludo, consumo, historico, variacion, factura, pago, fuga,
  reporte_falla, ayuda, fallback
"""
from __future__ import annotations
import re
import unicodedata


def _normalizar(texto: str) -> str:
    """minusculas + sin tildes, para hacer el match robusto."""
    t = texto.lower().strip()
    t = unicodedata.normalize("NFD", t)
    t = "".join(c for c in t if unicodedata.category(c) != "Mn")
    return t


# Orden IMPORTA: las intenciones mas especificas se evaluan primero.
_REGLAS: list[tuple[str, list[str]]] = [
    ("reporte_falla", [
        r"\bno tengo agua\b", r"\bsin agua\b", r"\bno hay agua\b",
        r"\bse fue el agua\b", r"\bfalla\b", r"\bdano\b", r"\baveria\b",
        r"\bbaja presion\b", r"\bagua sucia\b", r"\bagua turbia\b",
        r"\breportar\b", r"\bdenunciar\b",
    ]),
    ("fuga", [
        r"\bfuga\b", r"\bse subio\b", r"\bpor que subio\b", r"\bsubio mi consumo\b",
        r"\bporque subio\b", r"\baumento\b", r"\bgasto mucho\b", r"\bmuy alto\b",
        r"\banomalia\b",
    ]),
    ("pago", [
        r"\bpagar\b", r"\bpago\b", r"\bquiero pagar\b", r"\benlace\b",
        r"\blink de pago\b", r"\bcomo pago\b",
    ]),
    ("factura", [
        r"\bfactura\b", r"\bcuanto debo\b", r"\bdeuda\b", r"\bpendiente\b",
        r"\bcuenta de cobro\b", r"\bvencimiento\b", r"\bcuanto tengo que pagar\b",
    ]),
    ("historico", [
        r"\bhistorico\b", r"\bhistorial\b", r"\bultimos meses\b",
        r"\bmeses anteriores\b", r"\bmuestrame mi consumo\b", r"\btendencia\b",
        r"\bgrafica\b",
    ]),
    ("variacion", [
        r"\bvariacion\b", r"\bcambio mi consumo\b", r"\bcomparar\b",
        r"\bcomparado\b", r"\bdiferencia\b", r"\bvs el mes pasado\b",
    ]),
    ("consumo", [
        r"\bconsumo\b", r"\bcuanto consumi\b", r"\bcuanto gaste\b",
        r"\bmetros cubicos\b", r"\bm3\b", r"\beste mes\b", r"\bmi consumo\b",
    ]),
    ("saludo", [
        r"\bhola\b", r"\bbuenas\b", r"\bbuenos dias\b", r"\bbuenas tardes\b",
        r"\bbuenas noches\b", r"\bque tal\b", r"\bhey\b",
    ]),
    ("ayuda", [
        r"\bayuda\b", r"\bque puedes hacer\b", r"\bopciones\b", r"\bmenu\b",
        r"\bno se que\b", r"\bayudame\b", r"\bque haces\b",
    ]),
]


def clasificar(mensaje: str) -> str:
    """Devuelve la intencion detectada o 'fallback' si ninguna regla coincide."""
    t = _normalizar(mensaje)
    for intencion, patrones in _REGLAS:
        for patron in patrones:
            if re.search(patron, t):
                return intencion
    return "fallback"


def explicar_clasificacion(mensaje: str) -> dict:
    """Version trazable: devuelve la intencion y el patron que disparo el match."""
    t = _normalizar(mensaje)
    for intencion, patrones in _REGLAS:
        for patron in patrones:
            if re.search(patron, t):
                return {"intencion": intencion, "patron": patron, "texto_norm": t}
    return {"intencion": "fallback", "patron": None, "texto_norm": t}
