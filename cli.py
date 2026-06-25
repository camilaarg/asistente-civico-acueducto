"""
cli.py
------
Consola interactiva para probar el asistente SIN levantar el servidor ni usar
WhatsApp. Util para demostraciones y para capturar evidencias del TFM.

Uso:
    python cli.py                 # usa el usuario demo
    python cli.py --usuario C12345678   # usa un contrato especifico
"""
from __future__ import annotations
import argparse
from src.bot import AsistenteCivico
from src.services import RepositorioDatos
from src import config


def main():
    parser = argparse.ArgumentParser(description="Asistente Civico Acueducto (consola)")
    parser.add_argument("--usuario", default=None,
                        help="contrato_id o usuario_id (por defecto: usuario demo)")
    args = parser.parse_args()

    repo = RepositorioDatos()
    bot = AsistenteCivico(repo)
    u = repo.resolver_usuario(args.usuario) if args.usuario else repo.usuario_demo()
    uid = u["usuario_id"]

    print("=" * 64)
    print("  ASISTENTE CIVICO - ACUEDUCTO  |  " + config.ETIQUETA_SIMULADO)
    print(f"  Usuario activo: {u['nombre_usuario']} ({u['contrato_id']}, "
          f"{u['tipo_usuario']}, estrato {u.get('estrato')})")
    print("  Escribe tu mensaje. 'salir' para terminar.")
    print("=" * 64)

    while True:
        try:
            msg = input("\nTú: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n¡Hasta luego!")
            break
        if msg.lower() in {"salir", "exit", "quit"}:
            print("¡Hasta luego!")
            break
        if not msg:
            continue
        out = bot.responder(msg, uid)
        print(f"\n🤖 Asistente [{out['intencion']}]:")
        print(out["respuesta"])


if __name__ == "__main__":
    main()
