# -*- coding: utf-8 -*-
"""
Equivalencia de las versiones 1 y 2 del prototipo con los documentos de la medición de tiempos.

La medición de tiempos del 16 de noviembre de 2026 se hizo con la versión 1 (etiqueta `evaluacion-congelada`) y no se
repitió; la exactitud se evalúa con la versión 2 (`evaluacion-congelada-v2`). Entre las dos, el prototipo solo cambia en
`src/idp_terceros/certificacion_bancaria.py` (C6: rechaza lo que no parece una certificación bancaria) y en la instalación
del cuaderno en Colab (T11). Este script extrae cada versión desde su etiqueta a una carpeta temporal, corre en un proceso
aparte la lectura de cada certificación bancaria del kit de la medición y compara las salidas. Si son idénticas, lo que vio
el gestor en la vía asistida habría sido lo mismo con la versión 2. No es una medición nueva con personas.

Uso:
    python scripts/evaluacion/equivalencia_versiones.py [--kit sinteticos_kit_medicion_2026-11-08]
        [--fecha 2026-11-16]
"""
import argparse
import glob
import io
import json
import os
import subprocess
import sys
import tempfile
import zipfile

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CARPETA = os.path.join(RAIZ, "resultados", "medicion_2026-11-16")
V1, V2 = "evaluacion-congelada", "evaluacion-congelada-v2"
RUTAS = ["src/idp_terceros", "config"]
LECTOR = r"""
import datetime, glob, json, os, sys
sys.path.insert(0, os.path.join(os.getcwd(), "src"))
from idp_terceros.certificacion_bancaria import extraer_certificacion_bancaria
fecha = datetime.date.fromisoformat(sys.argv[2])
salida = {}
for ruta in sorted(glob.glob(os.path.join(sys.argv[1], "*_BANCO.pdf"))):
    r = extraer_certificacion_bancaria(ruta, fecha_referencia=fecha)
    salida[os.path.basename(ruta)] = json.loads(json.dumps(r, default=str, sort_keys=True))
print(json.dumps(salida, ensure_ascii=False))
"""


def comparar(a, b):
    """Cuántos documentos dan exactamente la misma salida en las dos versiones, y cuáles no."""
    nombres = sorted(set(a) | set(b))
    distintos = [n for n in nombres if a.get(n) != b.get(n)]
    return {"documentos": len(nombres), "identicos": len(nombres) - len(distintos), "distintos": distintos}


def _extraer_version(etiqueta, destino):
    datos = subprocess.run(["git", "-C", RAIZ, "archive", "--format=zip", etiqueta, *RUTAS], capture_output=True,
                           check=True).stdout
    zipfile.ZipFile(io.BytesIO(datos)).extractall(destino)
    return subprocess.run(["git", "-C", RAIZ, "rev-parse", "--short", f"{etiqueta}^{{commit}}"], capture_output=True,
                          text=True, check=True).stdout.strip()


def _leer(carpeta_version, pdfs, fecha):
    # El hijo escribe en UTF-8 aunque la consola de Windows use cp1252: si no, un nombre de banco con tilde deja la salida sin leer
    entorno = dict(os.environ, PYTHONIOENCODING="utf-8")
    r = subprocess.run([sys.executable, "-c", LECTOR, pdfs, fecha], cwd=carpeta_version, capture_output=True, text=True,
                       encoding="utf-8", check=True, env=entorno)
    return json.loads(r.stdout.strip().splitlines()[-1])


def archivos_que_cambian():
    salida = subprocess.run(["git", "-C", RAIZ, "diff", "--name-only", V1, V2, "--", "src", "config",
                             "Pipeline_IDP_Terceros.ipynb"], capture_output=True, text=True, check=True).stdout
    return salida.split()


def analizar(kit, fecha):
    pdfs = os.path.join(RAIZ, kit, "6_pdfs_por_doc_id")
    total = {t: len(glob.glob(os.path.join(pdfs, f"*_{t}.pdf"))) for t in ("RUT", "CAMARA", "BANCO")}
    with tempfile.TemporaryDirectory() as tmp:
        commits, salidas = {}, {}
        for etiqueta in (V1, V2):
            carpeta = os.path.join(tmp, etiqueta)
            commits[etiqueta] = _extraer_version(etiqueta, carpeta)
            salidas[etiqueta] = _leer(carpeta, pdfs, fecha)
    comp = comparar(salidas[V1], salidas[V2])
    estados = sorted({s.get("estado") for s in salidas[V2].values()})
    return {"kit": kit, "fecha_referencia": fecha, "versiones": commits, "archivos_que_cambian": archivos_que_cambian(),
            "documentos_del_kit": total, "certificaciones": comp, "estados_version_2": estados}


def informe(r):
    c = r["certificaciones"]
    t = r["documentos_del_kit"]
    lineas = [
        "# Equivalencia de las versiones 1 y 2 con los documentos de la medición de tiempos",
        "",
        f"Kit `{r['kit']}`, fecha de referencia {r['fecha_referencia']}. Versión 1: `{V1}` ({r['versiones'][V1]}); "
        f"versión 2: `{V2}` ({r['versiones'][V2]}). Comprobación del código, no una medición nueva con personas.",
        "",
        "Archivos del prototipo que cambian entre las dos versiones: "
        + ", ".join(f"`{a}`" for a in r["archivos_que_cambian"]) + ".",
        "",
        f"- Documentos del kit: {t['RUT']} RUT, {t['CAMARA']} certificados de cámara y {t['BANCO']} certificaciones bancarias.",
        f"- RUT y certificados de cámara: su código es idéntico en las dos versiones.",
        f"- Certificaciones bancarias: {c['identicos']} de {c['documentos']} dan exactamente la misma salida en las dos "
        f"versiones" + (f"; distintas: {', '.join(c['distintos'])}." if c["distintos"] else "."),
        f"- Estados de la versión 2 en esas certificaciones: {', '.join(str(e) for e in r['estados_version_2'])}.",
        "",
    ]
    return "\n".join(lineas)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    # Los documentos de la medición fueron los del kit del 8 de noviembre (docs/medicion-2026-11-16-exactitud.md, desviación)
    ap.add_argument("--kit", default="sinteticos_kit_medicion_2026-11-08")
    ap.add_argument("--fecha", default="2026-11-16")
    a = ap.parse_args()
    r = analizar(a.kit, a.fecha)
    with open(os.path.join(CARPETA, "equivalencia_v1_v2.json"), "w", encoding="utf-8") as f:
        json.dump(r, f, ensure_ascii=False, indent=1)
    with open(os.path.join(CARPETA, "equivalencia_v1_v2.md"), "w", encoding="utf-8") as f:
        f.write(informe(r))
    print(informe(r))
    return 0 if not r["certificaciones"]["distintos"] else 1


if __name__ == "__main__":
    sys.exit(main())
