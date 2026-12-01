# -*- coding: utf-8 -*-
"""
Ejemplos de entrada y salida con datos sintéticos (revisión de la asesora, R16, punto 4).

Genera en docs/ejemplos/ un RUT, un certificado de existencia y representación legal y una certificación bancaria de una persona
jurídica sintética (scripts/generar_documentos_sinteticos.py, semilla fija), la salida JSON de la versión 1 del prototipo para cada
uno y los dos paquetes de salida (para listas restrictivas y para el ERP). Las fechas son fijas para que el resultado sea el mismo en
cualquier equipo y cualquier día. Los documentos llevan la leyenda de documento sintético; ningún dato es real.

Uso:
    python scripts/evaluacion/ejemplos_sinteticos.py [--salida docs/ejemplos]
"""
import argparse
import io
import json
import os
import shutil
import sys
import tempfile
from datetime import datetime

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.join(os.environ.get("IDP_CODIGO") or RAIZ, "src"))
import idp_terceros  # noqa: E402,F401  el prototipo queda fijado en la copia evaluada (IDP_CODIGO) aunque otro script agregue después su src/
sys.path.insert(0, os.path.join(RAIZ, "scripts"))
SEMILLA = 2026
FECHA = datetime(2026, 11, 8)
AHORA = datetime(2026, 11, 8, 12, 0, 0)
ARCHIVOS = {"rut": "ejemplo_rut", "camara": "ejemplo_camara_de_comercio", "certificacion_bancaria": "ejemplo_certificacion_bancaria"}


def _json(datos):
    return json.dumps(datos, ensure_ascii=False, default=str, indent=1)


def generar(salida):
    import generar_documentos_sinteticos as gen
    from idp_terceros.camara_comercio import extraer_camara_comercio
    from idp_terceros.certificacion_bancaria import extraer_certificacion_bancaria
    from idp_terceros.modulo1 import FLUJO_GESTION_INTERNA
    from idp_terceros.paquetes import construir_paquetes
    from idp_terceros.parametros import PARAMETROS_ORIGEN
    from idp_terceros.rut import extraer_rut
    extractores = {"rut": extraer_rut, "camara": extraer_camara_comercio, "certificacion_bancaria": extraer_certificacion_bancaria}
    os.makedirs(salida, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        verdad = gen.generar(SEMILLA, 1, tmp, hoy=FECHA, tipo="juridica")[0]
        resultados = {}
        for clave, nombre in ARCHIVOS.items():
            pdf = os.path.join(salida, nombre + ".pdf")
            shutil.copyfile(os.path.join(tmp, verdad["archivos"][clave]), pdf)
            r = extractores[clave](pdf, fecha_referencia=FECHA)
            r.pop("archivo", None)
            r["fecha_referencia"] = FECHA.isoformat()
            r["parametros"] = dict(PARAMETROS_ORIGEN)
            resultados[clave] = r
            io.open(os.path.join(salida, nombre + ".json"), "w", encoding="utf-8", newline="\n").write(_json(r))
    tramite = {"codigo": "EJEMPLO-0001", "flujo": FLUJO_GESTION_INTERNA, "tipo_persona_esperado": "juridica",
               "rut_resultado": resultados["rut"], "cc_resultado": resultados["camara"],
               "cert_bancaria_resultado": resultados["certificacion_bancaria"], "medio_pago": "transferencia"}
    paquetes = construir_paquetes(tramite, ahora=AHORA)
    for nombre, p in (("paquete_listas_restrictivas", paquetes["listas"]), ("paquete_erp", paquetes["erp"])):
        io.open(os.path.join(salida, nombre + ".json"), "w", encoding="utf-8", newline="\n").write(_json(p))
    return {"documentos": len(ARCHIVOS), "estados": {k: v["estado"] for k, v in paquetes.items()}}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--salida", default=os.path.join(RAIZ, "docs", "ejemplos"))
    args = ap.parse_args(argv)
    print(generar(args.salida))
    return 0


if __name__ == "__main__":
    sys.exit(main())
