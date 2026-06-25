"""
app/main.py
-----------
FASE 4: capa de canal. Expone el asistente como un servicio web (FastAPI).

Endpoints:
  GET  /              -> healthcheck
  POST /chat          -> MODO LOCAL/SIMULADO (JSON). No requiere credenciales.
  POST /webhook/twilio-> integracion con Twilio WhatsApp (form-urlencoded).
                          Solo se activa si el modo no es 'simulado'.

Diseno de "doble modo": el prototipo corre 100% local para evaluacion academica
(sin credenciales ni internet) y, al mismo tiempo, deja lista la integracion real
con WhatsApp via Twilio. Se selecciona con la variable de entorno BOT_MODE.

Patron arquitectonico: webhook event-driven. El proveedor de mensajeria envia un
POST por cada mensaje entrante; el servidor responde con el texto a entregar.
"""
from __future__ import annotations
import json
import os
import time
import datetime as dt
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, Request, Form
from fastapi.responses import JSONResponse, PlainTextResponse
from pydantic import BaseModel

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src import config
from src.bot import AsistenteCivico
from src.services import RepositorioDatos

load_dotenv()
BOT_MODE = os.getenv("BOT_MODE", "simulado")  # 'simulado' | 'twilio'

app = FastAPI(title="Asistente Civico Acueducto (Piloto TFM)", version="1.0")

# Se carga una sola vez (los datasets deben existir: corre src.pipeline antes).
_repo = RepositorioDatos()
_bot = AsistenteCivico(_repo)

config.LOGS_DIR.mkdir(parents=True, exist_ok=True)
_LOG_PATH = config.LOGS_DIR / "interacciones.jsonl"


def _log_interaccion(canal: str, mensaje: str, salida: dict, ms: float):
    """Registra cada interaccion (sin datos personales reales) para evidencia."""
    registro = {
        "ts": dt.datetime.now().isoformat(timespec="seconds"),
        "canal": canal,
        "mensaje": mensaje,
        "intencion": salida["intencion"],
        "usuario_id": salida["usuario_id"],
        "respuesta": salida["respuesta"],
        "latencia_ms": round(ms, 1),
    }
    with open(_LOG_PATH, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(registro, ensure_ascii=False) + "\n")


# --- Modelos de entrada -----------------------------------------------------
class ChatIn(BaseModel):
    mensaje: str
    usuario_id: str | None = None   # contrato_id o usuario_id; None = usuario demo


# --- Endpoints --------------------------------------------------------------
@app.get("/")
def health():
    return {"status": "ok", "modo": BOT_MODE,
            "usuarios_cargados": int(len(_repo.usuarios)),
            "etiqueta": config.ETIQUETA_SIMULADO}


@app.post("/chat")
def chat(payload: ChatIn):
    """Modo local/simulado: recibe y responde JSON. Sin credenciales."""
    t0 = time.perf_counter()
    salida = _bot.responder(payload.mensaje, payload.usuario_id)
    ms = (time.perf_counter() - t0) * 1000
    _log_interaccion("local", payload.mensaje, salida, ms)
    return JSONResponse({**salida, "latencia_ms": round(ms, 1)})


@app.post("/webhook/twilio")
async def webhook_twilio(Body: str = Form(default=""), From: str = Form(default="")):
    """
    Webhook para Twilio WhatsApp. Twilio envia 'Body' (texto) y 'From' (numero).
    Responde en formato TwiML. Solo operativo si BOT_MODE != 'simulado'.
    En el piloto NO se almacena el numero real: se usa solo el usuario demo.
    """
    if BOT_MODE == "simulado":
        return PlainTextResponse(
            "Modo simulado activo. Configura BOT_MODE=twilio y credenciales en .env.",
            status_code=200)
    t0 = time.perf_counter()
    salida = _bot.responder(Body, usuario_id=None)  # privacidad: no se mapea el numero real
    ms = (time.perf_counter() - t0) * 1000
    _log_interaccion("twilio", Body, salida, ms)
    twiml = (f"<?xml version='1.0' encoding='UTF-8'?>"
             f"<Response><Message>{salida['respuesta']}</Message></Response>")
    return PlainTextResponse(twiml, media_type="application/xml")
