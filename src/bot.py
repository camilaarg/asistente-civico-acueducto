"""
bot.py
------
Logica conversacional del asistente, INDEPENDIENTE del canal (WhatsApp/Twilio/
consola). Recibe un mensaje + identificador de usuario, clasifica la intencion,
consulta la capa de servicios y devuelve una respuesta en LENGUAJE SENCILLO.

Principios de redaccion (accesibilidad para adultos mayores y baja alfabetizacion
digital, Pradhan et al., 2020):
  - frases cortas, sin tecnicismos,
  - una idea principal por mensaje,
  - siempre orientado a una accion concreta,
  - los importes y datos provienen de la capa de datos (no se inventan).

Toda respuesta de pago incluye la ETIQUETA_SIMULADO (privacidad/transparencia).
"""
from __future__ import annotations
from . import config
from .intents import clasificar
from .services import RepositorioDatos


def _money(cop: float) -> str:
    return f"${int(cop):,.0f} COP".replace(",", ".")


class AsistenteCivico:
    def __init__(self, repo: RepositorioDatos | None = None):
        self.repo = repo or RepositorioDatos()

    # ----------------------------------------------------------------------
    def responder(self, mensaje: str, usuario_id: str | None = None) -> dict:
        """
        Punto de entrada. Devuelve dict con: intencion, respuesta y datos
        consultados (para logging y trazabilidad/evaluacion).
        """
        intencion = clasificar(mensaje)
        usuario = (self.repo.resolver_usuario(usuario_id) if usuario_id
                   else self.repo.usuario_demo())
        uid = usuario["usuario_id"]

        handler = getattr(self, f"_h_{intencion}", self._h_fallback)
        respuesta, datos = handler(uid, usuario, mensaje)
        return {"intencion": intencion, "respuesta": respuesta,
                "usuario_id": uid, "datos": datos}

    # ----- Handlers por intencion -----------------------------------------
    def _h_saludo(self, uid, usuario, _msg):
        nombre = usuario["nombre_usuario"]
        r = (f"¡Hola! 👋 Soy tu asistente del acueducto. "
             f"Puedo ayudarte con tu consumo, tu factura, pagos y reportes de falla.\n"
             f"Escribe *ayuda* para ver todo lo que puedo hacer.")
        return r, {"nombre": nombre}

    def _h_ayuda(self, uid, usuario, _msg):
        r = ("Puedo ayudarte con:\n"
             "• *Consumo*: cuánto gastaste este mes\n"
             "• *Histórico*: tus últimos meses\n"
             "• *Factura*: cuánto debes y cuándo vence\n"
             "• *Pago*: te doy un enlace de pago\n"
             "• *Fugas*: reviso si tu consumo subió mucho\n"
             "• *Reportar*: si no tienes agua o hay una falla\n\n"
             "Solo escríbeme con tus palabras, por ejemplo: "
             "“¿cuánto consumí este mes?”")
        return r, {}

    def _h_consumo(self, uid, usuario, _msg):
        c = self.repo.consumo_actual(uid)
        if not c:
            return "No encontré tu consumo todavía.", {}
        prom = c["consumo_promedio_historico"]
        comp = ("igual a tu promedio" if abs(c["variacion_porcentual"]) < 8
                else f"{abs(c['variacion_porcentual']):.0f}% "
                     f"{'más' if c['variacion_porcentual'] > 0 else 'menos'} que tu promedio")
        r = (f"Este mes ({c['periodo']}) consumiste *{c['consumo_m3']:.0f} m³* de agua.\n"
             f"Tu promedio normal es {prom:.0f} m³, así que vas {comp}.")
        if c["posible_fuga"]:
            r += "\n⚠️ Tu consumo subió bastante. Podría ser una *fuga*. Escribe *fuga* y te explico."
        return r, c

    def _h_historico(self, uid, usuario, _msg):
        h = self.repo.historico_consumo(uid, n=6)
        if not h:
            return "Aún no tengo tu histórico.", {}
        lineas = "\n".join(f"• {x['periodo']}: {x['consumo_m3']:.0f} m³" for x in h)
        tendencia = self.repo.tendencia(uid)
        r = (f"Estos son tus últimos meses de consumo:\n{lineas}\n\n"
             f"Tu tendencia general va *{tendencia}*.")
        return r, {"historico": h, "tendencia": tendencia}

    def _h_variacion(self, uid, usuario, _msg):
        c = self.repo.consumo_actual(uid)
        if not c:
            return "No encontré datos para comparar.", {}
        signo = "subió" if c["variacion_porcentual"] > 0 else "bajó"
        r = (f"Tu consumo {signo} *{abs(c['variacion_porcentual']):.0f}%* respecto a tu "
             f"promedio ({c['consumo_promedio_historico']:.0f} m³).\n"
             f"Este mes fueron {c['consumo_m3']:.0f} m³.")
        if c["posible_fuga"]:
            r += "\nEs un cambio grande: te recomiendo revisar si hay una fuga."
        return r, c

    def _h_factura(self, uid, usuario, _msg):
        f = self.repo.factura_actual(uid)
        if not f:
            return "No encontré una factura a tu nombre.", {}
        if f["estado_factura"] == "pendiente":
            r = (f"Tienes una factura *pendiente* de {_money(f['valor_factura'])}.\n"
                 f"Vence el {f['fecha_vencimiento']}.\n"
                 f"Si quieres pagar, escribe *pagar*.")
        else:
            r = (f"¡Buenas noticias! Tu factura de {f['periodo']} está *pagada* "
                 f"({_money(f['valor_factura'])}). No tienes deudas pendientes. ✅")
        return r, f

    def _h_pago(self, uid, usuario, _msg):
        f = self.repo.factura_actual(uid)
        if not f:
            return "No encontré una factura para pagar.", {}
        if f["estado_factura"] != "pendiente":
            return ("No tienes facturas pendientes ahora mismo. ✅", f)
        enlace = f["enlace_pago_simulado"]
        r = (f"Para pagar tu factura de {_money(f['valor_factura'])} usa este enlace:\n"
             f"{enlace}\n\n"
             f"{config.ETIQUETA_SIMULADO}\n"
             f"Este enlace es de prueba y NO realiza un cobro real.")
        return r, f

    def _h_fuga(self, uid, usuario, _msg):
        c = self.repo.consumo_actual(uid)
        if not c:
            return "No encontré tu consumo para revisar.", {}
        if c["posible_fuga"]:
            r = (f"Revisé tu consumo: este mes fueron *{c['consumo_m3']:.0f} m³*, "
                 f"un *{c['variacion_porcentual']:.0f}% más* que tu promedio "
                 f"({c['consumo_promedio_historico']:.0f} m³).\n"
                 f"Eso es bastante alto y *podría ser una fuga*. 💧\n"
                 f"Te sugiero: revisa llaves y baños, y mira el medidor con todo cerrado. "
                 f"Si sigue girando, puede haber una fuga. ¿Quieres *reportar* una falla?")
        else:
            r = (f"Revisé tu consumo y está dentro de lo normal "
                 f"({c['consumo_m3']:.0f} m³, cerca de tu promedio de "
                 f"{c['consumo_promedio_historico']:.0f} m³). No veo señales de fuga. 👍")
        return r, c

    def _h_reporte_falla(self, uid, usuario, msg):
        # Clasificacion simple del tipo de falla a partir del mensaje
        t = msg.lower()
        if "presion" in t or "presión" in t:
            tipo = "baja_presion"
        elif "turbia" in t or "sucia" in t:
            tipo = "agua_turbia"
        elif "fuga" in t:
            tipo = "fuga_via_publica"
        else:
            tipo = "sin_servicio"
        rep = self.repo.registrar_falla(uid, tipo, descripcion=msg[:120])
        r = (f"Registré tu reporte. ✅\n"
             f"Número de caso: *{rep['reporte_falla_id']}*\n"
             f"Tipo: {tipo.replace('_', ' ')}\n"
             f"Estado: {rep['estado_reporte']}\n\n"
             f"Te avisaremos sobre el avance. Guarda tu número de caso.\n"
             f"{config.ETIQUETA_SIMULADO}")
        return r, rep

    def _h_fallback(self, uid, usuario, _msg):
        r = ("Disculpa, no entendí bien tu mensaje. 🤔\n"
             "Puedo ayudarte con tu *consumo*, *factura*, *pagos*, *fugas* o "
             "*reportar una falla*.\n"
             "Escribe *ayuda* para ver las opciones.")
        return r, {}
