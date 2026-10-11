# -*- coding: utf-8 -*-
"""
Distribución del score de extracción (el que decide la aprobación automática) en documentos sintéticos, limpios y con
un defecto sembrado. Sirve para ver cuánto se mueve el puntaje con la calidad del documento; ver
docs/umbral-aprobacion-automatica.md.

Uso:
    python scripts/distribucion_score.py
"""
import copy
import json
import os
import statistics
import sys
import tempfile

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "src"))
sys.path.insert(0, os.path.join(RAIZ, "scripts"))

import generar_documentos_sinteticos as gen  # noqa: E402
from idp_terceros.camara_comercio import extraer_camara_comercio  # noqa: E402
from idp_terceros.certificacion_bancaria import extraer_certificacion_bancaria  # noqa: E402
from idp_terceros.modulo1 import FLUJO_GESTION_INTERNA  # noqa: E402
from idp_terceros.modulo3 import cruzar_documentos  # noqa: E402
from idp_terceros.modulo4 import UMBRAL_APROBACION_AUTOMATICA, calcular_score_extraccion  # noqa: E402
from idp_terceros.rut import extraer_rut  # noqa: E402


def score(rut, cc, cb, medio_pago="transferencia"):
    """Con tarjeta no hay certificación bancaria: el score se calcula sin ella."""
    cb = cb if medio_pago == "transferencia" else None
    reporte = cruzar_documentos(rut, cc, cb)
    return calcular_score_extraccion(rut, cc, cb, reporte, medio_pago=medio_pago, flujo=FLUJO_GESTION_INTERNA)["score"]


def extraer_lote(carpeta, tipo, semilla=41, cantidad=30):
    gen.generar(semilla, cantidad, carpeta, tipo=tipo)
    with open(os.path.join(carpeta, "verdad.json"), encoding="utf-8") as f:
        terceros = json.load(f)["terceros"]
    lote = []
    for t in terceros:
        rut = extraer_rut(os.path.join(carpeta, t["archivos"]["rut"]))
        cc = extraer_camara_comercio(os.path.join(carpeta, t["archivos"]["camara"])) if "camara" in t["archivos"] else None
        cb = extraer_certificacion_bancaria(os.path.join(carpeta, t["archivos"]["certificacion_bancaria"]))
        lote.append((rut, cc, cb))
    return lote


DEFECTOS = {
    "NIT distinto en la cámara (el flujo lo rechaza al cargar)": lambda r, c, b: c["campos"]["nit"].update(valor="999999999"),
    "razón social distinta en la cámara": lambda r, c, b: c["campos"]["razon_social"].update(valor="OTRA EMPRESA DISTINTA LTDA"),
    "titular de la cuenta distinto": lambda r, c, b: b["campos"]["nombre_titular"].update(valor="TITULAR TOTALMENTE DISTINTO"),
    "número de cuenta equivocado (misma confianza)": lambda r, c, b: b["campos"]["numero_cuenta"].update(valor="000000000000"),
    "cédulas de representantes equivocadas en el RUT": lambda r, c, b: [x.update(numero_identificacion="10000000") for x in r.get("representantes", [])],
    "socios omitidos en el RUT": lambda r, c, b: r.update(socios=[]),
}


def resumen(nombre, valores, umbral):
    print(f"{nombre}: n={len(valores)} mínimo={min(valores)} mediana={statistics.median(valores)} máximo={max(valores)} "
          f"| >= 95: {sum(v >= 95 for v in valores)} | >= {umbral}: {sum(v >= umbral for v in valores)}")


def main():
    umbral = UMBRAL_APROBACION_AUTOMATICA
    with tempfile.TemporaryDirectory() as d1, tempfile.TemporaryDirectory() as d2:
        juridicas, naturales = extraer_lote(d1, "juridica"), extraer_lote(d2, "natural")
    print(f"Umbral vigente de aprobación automática: {umbral} %\n")
    for medio in ("transferencia", "tarjeta_credito"):
        resumen(f"Personas jurídicas limpias, pago por {medio}", [score(*x, medio) for x in juridicas], umbral)
        resumen(f"Personas naturales limpias, pago por {medio}", [score(*x, medio) for x in naturales], umbral)
    print("\nUn defecto sembrado a la vez sobre las jurídicas:")
    for nombre, aplicar in DEFECTOS.items():
        valores = []
        for r, c, b in juridicas:
            r2, c2, b2 = copy.deepcopy(r), copy.deepcopy(c), copy.deepcopy(b)
            aplicar(r2, c2, b2)
            valores.append(score(r2, c2, b2))
        print(f"  {nombre}: mediana={statistics.median(valores)} | aprobarían solos: {sum(v >= umbral for v in valores)} de {len(valores)}")


if __name__ == "__main__":
    main()
