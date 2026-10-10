# -*- coding: utf-8 -*-
"""
El cuaderno corre en Colab SIN el repositorio al lado: no puede leer archivos de `src/`. Hallado en una prueba en Colab:
el cierre de un trámite se caía con FileNotFoundError porque la tabla del ICA de Bogotá se leía de un archivo del
repositorio. Estas pruebas ejecutan el cuaderno desde una carpeta vacía y verifican que los datos viajan con él.
"""
import json
import os
import subprocess
import sys

import pytest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CUADERNO = os.path.join(RAIZ, "Modulo2_Extraccion_RUT.ipynb")
TARIFAS = os.path.join(RAIZ, "src", "idp_terceros", "datos", "tarifas_ica_bogota.json")

SCRIPT_CUADERNO = r'''
import io, json, os, sys
nb = json.load(io.open(sys.argv[1], encoding="utf-8"))
g = {}
for i, c in enumerate(nb["cells"]):
    if c["cell_type"] != "code":
        continue
    src = "".join(c["source"])
    if (src.strip().startswith("!") or "files." in src or "for ruta in rutas" in src or "demo.launch(" in src
            or "for fname in " in src.replace(" ", "") or "google.colab" in src):
        continue
    exec(compile(src, f"celda_{i}", "exec"), g)
if sys.argv[2] == "sin_embebidas":
    g.pop("TARIFAS_ICA_BOGOTA_EMBEBIDAS", None)
tramite = {"rut_resultado": {"campos": {"ciudad": {"valor": "Bogotá, D.C."},
                                         "actividad_principal_codigo": {"valor": "4641"}}}}
r = g["interpretar_ica_bogota"](tramite)
print(json.dumps({"estado": r["estado"], "origen": r["origen"], "cwd_sin_src": not os.path.exists("src")}))
'''


def _correr_desde_carpeta_vacia(tmp_path, modo):
    r = subprocess.run([sys.executable, "-c", SCRIPT_CUADERNO, CUADERNO, modo], cwd=str(tmp_path),
                       capture_output=True, text=True, timeout=300, env={**os.environ, "PYTHONPATH": ""})
    assert r.returncode == 0, r.stderr[-1500:]
    return json.loads(r.stdout.strip().splitlines()[-1])


def test_la_tabla_embebida_en_el_cuaderno_coincide_con_el_archivo():
    with open(CUADERNO, encoding="utf-8") as f:
        celdas = json.load(f)["cells"]
    celda = next("".join(c["source"]) for c in celdas
                 if c["cell_type"] == "code" and "TARIFAS_ICA_BOGOTA_EMBEBIDAS =" in "".join(c["source"]))
    espacio = {}
    exec(celda, espacio)
    with open(TARIFAS, encoding="utf-8") as f:
        assert espacio["TARIFAS_ICA_BOGOTA_EMBEBIDAS"] == json.load(f), (
            "La copia embebida en el cuaderno no coincide con el JSON: corra scripts/embeber_tarifas_en_cuaderno.py")


def test_el_ica_se_interpreta_en_el_cuaderno_sin_el_repositorio(tmp_path):
    r = _correr_desde_carpeta_vacia(tmp_path, "con_embebidas")
    assert r["cwd_sin_src"] is True
    assert r["estado"] != "TABLA_NO_DISPONIBLE" and r["estado"] in ("GRAVADA", "NO_GRAVADA", "AMBIGUA", "NO_ENCONTRADA")


def test_sin_la_tabla_el_ica_pasa_a_manual_y_no_tumba_el_cierre(tmp_path):
    r = _correr_desde_carpeta_vacia(tmp_path, "sin_embebidas")
    assert r["estado"] == "TABLA_NO_DISPONIBLE" and r["origen"] == "manual"


def test_la_celda_embebida_va_antes_de_la_interfaz():
    """demo.launch bloquea la ejecución en Colab: lo que esté después no se ejecuta mientras la interfaz está abierta."""
    with open(CUADERNO, encoding="utf-8") as f:
        celdas = json.load(f)["cells"]
    # solo celdas de código: el texto explicativo también menciona demo.launch
    textos = ["".join(c["source"]) if c["cell_type"] == "code" else "" for c in celdas]
    embebida = next(i for i, t in enumerate(textos) if "TARIFAS_ICA_BOGOTA_EMBEBIDAS =" in t)
    paquetes = next(i for i, t in enumerate(textos) if t.startswith("# =====") and "# PAQUETES DE SALIDA" in t)
    interfaz = next(i for i, t in enumerate(textos) if t.startswith("with gr.Blocks("))
    lanzamiento = next(i for i, t in enumerate(textos) if "demo.launch(" in t)
    assert embebida < interfaz < lanzamiento and paquetes < interfaz
