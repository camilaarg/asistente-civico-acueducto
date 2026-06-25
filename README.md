# Asistente Cívico con IA para la gestión de servicios públicos municipales (acueducto)

Prototipo funcional (piloto experimental) del Trabajo Fin de Máster — UNIR,
Máster Universitario en Transformación Digital a través de Tecnologías Disruptivas.

**Autora:** Camila Alejandra Rodríguez Garzón
**Director:** David Escuin Finol

> ⚠️ **Aviso:** Todos los usuarios, contratos, facturas, enlaces de pago y
> reportes son **simulados**. El piloto usa como base un dataset **abierto y
> agregado** (datos.gov.co); ninguna variable corresponde a una persona real
> identificable. Privacidad desde el diseño.

---

## 1. Qué hace

Un asistente conversacional (canal WhatsApp / modo local) que, en lenguaje
sencillo, permite a un ciudadano:

- consultar su **consumo** del mes y compararlo con su promedio,
- ver su **histórico** y tendencia,
- consultar su **factura** (valor, vencimiento, estado),
- obtener un **enlace de pago** simulado,
- recibir **alertas de posible fuga**,
- **reportar una falla** del servicio y obtener un número de caso.

---

## 2. Arquitectura (resumen)

```
data/raw/HISTORICO...csv   (dataset real, agregado)
          │
          ▼
   [Fase 1] data_loader.py      → carga + diagnóstico de calidad
          │
          ▼
   [Fase 2] synthetic_generator → usuarios, consumo, facturas, reportes
          │                         (anclados al promedio real por clase)
          ▼
   [Fase 3] anomaly.py          → indicadores + detección de fugas (regla)
          │
          ▼
   data/processed/*.csv  +  diccionario_datos.csv
          │
          ▼
   [Fase 4] services.py (cerebro) → bot.py (lenguaje sencillo) → app/main.py
                                     intents.py (clasificador)     (FastAPI)
          │
          ▼
   [Fase 5] tests/ + matriz de pruebas → evaluación
```

---

## 3. Instalación

Requiere **Python 3.11+**.

```bash
# 1) Crear y activar entorno virtual
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

# 2) Instalar dependencias
pip install -r requirements.txt

# 3) Copiar variables de entorno
cp .env.example .env
```

---

## 4. Generar el dataset (Fases 1–3)

```bash
python -m src.pipeline
```

Esto crea en `data/processed/`:
`usuarios.csv`, `consumo.csv`, `facturas.csv`, `reportes.csv`,
`diccionario_datos.csv`, `diagnostico_calidad.json`,
`evaluacion_anomalias.json`.

---

## 5. Probar el bot en consola (sin servidor)

```bash
python cli.py
```

Prueba escribiendo, por ejemplo:

```
hola
¿cuánto consumí este mes?
muéstrame mi histórico
¿tengo factura pendiente?
quiero pagar
¿por qué subió mi consumo?
no tengo agua
ayuda
```

Para usar un contrato concreto:

```bash
python cli.py --usuario C12345678
```

---

## 6. Iniciar el bot como servicio web (modo local/simulado)

```bash
uvicorn app.main:app --reload --port 8000
```

Probar con `curl`:

```bash
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"mensaje": "¿cuánto consumí este mes?", "usuario_id": null}'
```

Healthcheck: `http://localhost:8000/` · Docs interactivas: `http://localhost:8000/docs`

Cada interacción se registra en `logs/interacciones.jsonl` (evidencia del TFM).

---

## 7. Conectar a WhatsApp real (opcional, Twilio)

1. Crear cuenta en Twilio y activar el **WhatsApp Sandbox**.
2. En `.env`: `BOT_MODE=twilio` y las credenciales `TWILIO_*`.
3. Exponer el servidor con `ngrok http 8000`.
4. En el Sandbox de Twilio, configurar el webhook entrante a:
   `https://<tu-ngrok>.ngrok.io/webhook/twilio`

> El piloto **no** almacena el número real del remitente (privacidad).

---

## 8. Ejecutar las pruebas (Fase 5)

```bash
pytest -q
```

Cubre: detección de anomalías, clasificación de intenciones y coherencia de
respuestas. La matriz de casos de prueba completa está en
`docs/matriz_pruebas.md`.

---

## 9. Estructura del repositorio

```
asistente-civico-acueducto/
├── README.md
├── requirements.txt
├── .env.example
├── cli.py                      # consola de prueba
├── data/
│   ├── raw/                    # dataset real (agregado)
│   └── processed/              # datasets generados + diccionario + métricas
├── src/
│   ├── config.py               # semilla, rutas, umbrales (reproducibilidad)
│   ├── data_loader.py          # Fase 1: carga + diagnóstico
│   ├── synthetic_generator.py  # Fase 2: datos sintéticos individualizados
│   ├── anomaly.py              # Fase 3: indicadores + detección de fugas
│   ├── data_dictionary.py      # diccionario de datos (trazabilidad)
│   ├── pipeline.py             # orquestador Fases 1–3
│   ├── services.py             # "cerebro": consultas estructuradas
│   ├── intents.py              # clasificador de intenciones (reglas)
│   └── bot.py                  # respuestas en lenguaje sencillo
├── app/
│   └── main.py                 # FastAPI: /chat y /webhook/twilio
├── tests/                      # pytest
└── docs/                       # textos académicos y tablas para el TFM
```
