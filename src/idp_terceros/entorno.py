# -*- coding: utf-8 -*-
# ARCHIVO GENERADO — no editar a mano.
# Fuente: Modulo2_Extraccion_RUT.ipynb (celdas 3)
# Regenerar con: python scripts/build_src_from_notebook.py

# =====================================================================
# REGISTRO DEL ENTORNO (T8) — versiones con las que se corre cada evaluación
# =====================================================================
import json
import os
import platform
import subprocess
import sys
from datetime import datetime
from importlib import metadata

PAQUETES_DEL_PROYECTO = ["pdfplumber", "pdf2image", "pytesseract", "gradio", "rapidfuzz", "openpyxl", "jsonschema",
                         "PyYAML", "pytest"]


def _primera_linea_de(comando):
    """Primera línea de la salida de un programa externo, o None si no está instalado."""
    try:
        r = subprocess.run(comando, capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.SubprocessError):
        return None
    lineas = (r.stdout + "\n" + r.stderr).strip().splitlines()
    return lineas[0].strip() if lineas else None


def _version_de(paquete):
    try:
        return metadata.version(paquete)
    except metadata.PackageNotFoundError:
        return None


def _idiomas_de_tesseract():
    try:
        r = subprocess.run(["tesseract", "--list-langs"], capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.SubprocessError):
        return None
    return [linea.strip() for linea in r.stdout.splitlines()[1:] if linea.strip()]


def registrar_entorno(ruta="resultados/entorno.json"):
    """Guarda en `ruta` la versión de Python, de cada paquete del proyecto, de Tesseract (con sus idiomas) y de poppler.

    Cada corrida de evaluación debe quedar asociada a este archivo: sin él no se sabe con qué motor de OCR se obtuvo un
    resultado. Devuelve el diccionario que escribió."""
    datos = {
        "fecha_registro": datetime.now().isoformat(timespec="seconds"),
        "python": sys.version.split()[0],
        "plataforma": platform.platform(),
        "paquetes": {nombre: _version_de(nombre) for nombre in PAQUETES_DEL_PROYECTO},
        "tesseract": {"version": _primera_linea_de(["tesseract", "--version"]), "idiomas": _idiomas_de_tesseract()},
        "poppler": _primera_linea_de(["pdftoppm", "-v"]),
    }
    carpeta = os.path.dirname(os.path.abspath(ruta))
    os.makedirs(carpeta, exist_ok=True)
    with open(ruta, "w", encoding="utf-8") as f:
        json.dump(datos, f, ensure_ascii=False, indent=1)
    return datos


# En el cuaderno se registra al arrancar; al importar el módulo no hace nada.
if __name__ == "__main__":
    registrar_entorno()
