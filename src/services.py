"""
services.py
-----------
Capa de SERVICIOS de datos: el "cerebro" del asistente. Son funciones puras que
leen los datasets procesados y devuelven datos estructurados. El bot NUNCA
inventa informacion: solo invoca estas funciones y traduce su salida a lenguaje
sencillo. Esto materializa la arquitectura "el modelo consulta datos
estructurados" recomendada para reducir alucinaciones en chatbots publicos
(Papadopoulos et al., 2025).

Persistencia: CSV en data/processed (simple y trazable para un piloto).
Los reportes de falla nuevos se anexan a reportes.csv en runtime.
"""
from __future__ import annotations
import csv
import datetime as dt
from pathlib import Path
import pandas as pd
from . import config


class RepositorioDatos:
    """Carga los datasets procesados una sola vez y expone consultas."""

    def __init__(self, processed_dir: Path | None = None):
        self.dir = processed_dir or config.PROCESSED_DIR
        self.usuarios = pd.read_csv(self.dir / "usuarios.csv")
        self.consumo = pd.read_csv(self.dir / "consumo.csv")
        self.facturas = pd.read_csv(self.dir / "facturas.csv")
        self.reportes_path = self.dir / "reportes.csv"
        self.reportes = pd.read_csv(self.reportes_path)

    # --- Resolucion de usuario ---------------------------------------------
    def resolver_usuario(self, identificador: str) -> dict | None:
        """Busca un usuario por contrato_id o por usuario_id."""
        ident = str(identificador).strip().upper()
        m = self.usuarios[
            (self.usuarios["contrato_id"].str.upper() == ident)
            | (self.usuarios["usuario_id"].str.upper() == ident)
        ]
        return m.iloc[0].to_dict() if len(m) else None

    def usuario_demo(self) -> dict:
        """Devuelve un usuario por defecto (para el modo demo sin login)."""
        return self.usuarios.iloc[0].to_dict()

    # --- Consumo ------------------------------------------------------------
    def consumo_actual(self, usuario_id: str) -> dict | None:
        c = self.consumo[(self.consumo["usuario_id"] == usuario_id)]
        if not len(c):
            return None
        fila = c.sort_values(["anio", "mes"]).iloc[-1]
        return fila.to_dict()

    def historico_consumo(self, usuario_id: str, n: int = 6) -> list[dict]:
        c = self.consumo[self.consumo["usuario_id"] == usuario_id]
        c = c.sort_values(["anio", "mes"]).tail(n)
        return c[["periodo", "consumo_m3"]].to_dict("records")

    def tendencia(self, usuario_id: str) -> str:
        h = self.historico_consumo(usuario_id, n=3)
        if len(h) < 2:
            return "estable"
        if h[-1]["consumo_m3"] > h[0]["consumo_m3"] * 1.1:
            return "al alza"
        if h[-1]["consumo_m3"] < h[0]["consumo_m3"] * 0.9:
            return "a la baja"
        return "estable"

    # --- Facturas -----------------------------------------------------------
    def factura_actual(self, usuario_id: str) -> dict | None:
        f = self.facturas[self.facturas["usuario_id"] == usuario_id]
        if not len(f):
            return None
        return f.sort_values("periodo").iloc[-1].to_dict()

    # --- Reportes de falla --------------------------------------------------
    def registrar_falla(self, usuario_id: str, tipo: str,
                        descripcion: str = "") -> dict:
        nuevo_num = len(self.reportes) + 1
        reporte = {
            "reporte_falla_id": f"R{nuevo_num:05d}",
            "usuario_id": usuario_id,
            "tipo_reporte": tipo,
            "estado_reporte": "registrado",
            "fecha_reporte": dt.date.today().isoformat(),
            "descripcion": descripcion or "Reporte generado desde el asistente.",
        }
        # Persistencia: anexar a CSV
        with open(self.reportes_path, "a", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(fh, fieldnames=list(reporte.keys()))
            writer.writerow(reporte)
        self.reportes = pd.concat(
            [self.reportes, pd.DataFrame([reporte])], ignore_index=True)
        return reporte
