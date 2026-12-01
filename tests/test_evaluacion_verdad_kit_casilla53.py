# -*- coding: utf-8 -*-
"""La casilla 53 de cada RUT del kit pasa a la hoja Responsabilidades_verificadas, desde la verdad del generador.

Sin esa hoja, la evaluación de la extracción no puede medir la lista de códigos de la casilla 53 (Tabla G3)."""
import importlib.util
import json
import os
import sys
from datetime import datetime

import pytest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _cargar(nombre, *ruta):
    spec = importlib.util.spec_from_file_location(nombre, os.path.join(RAIZ, *ruta))
    modulo = importlib.util.module_from_spec(spec)
    sys.modules[nombre] = modulo
    spec.loader.exec_module(modulo)
    return modulo


armar = _cargar("armar_kit_medicion_c53", "scripts", "evaluacion", "armar_kit_medicion.py")
oe4 = _cargar("evaluar_oe4_c53", "scripts", "evaluar_oe4.py")
herramienta = _cargar("verdad_desde_kit_c53", "scripts", "evaluacion", "verdad_desde_kit.py")
extraccion = _cargar("evaluar_extraccion_c53", "scripts", "evaluacion", "evaluar_extraccion.py")


@pytest.fixture(scope="module")
def kit(tmp_path_factory):
    salida = str(tmp_path_factory.mktemp("kit_c53") / "kit")
    armar.armar(salida, 3105, datetime(2026, 10, 18), excluidos_nit=frozenset())
    herramienta.llenar(salida)
    return salida


def test_escribe_los_codigos_de_cada_rut_desde_la_verdad_del_generador(kit):
    n = herramienta.llenar_casilla_53(kit)
    libro = os.path.join(kit, "3_hoja_de_captura.xlsx")
    filas = extraccion.leer_casilla_53(libro)
    assert filas is not None and len(filas) == n
    with open(os.path.join(kit, "4_verdad_y_manifiesto", "verdad_kit.json"), encoding="utf-8") as f:
        verdad = json.load(f)
    datos = oe4.cargar_verificacion(libro)
    ruts = [d["doc_id"] for d in datos["Documentos"] if d["tipo_documento"] == "rut"]
    assert n == len(ruts)
    por_doc = {f["doc_id"]: f for f in filas}
    for doc_id in ruts:
        esperados = {str(c).zfill(2) for c in verdad[doc_id.split("_")[0]].get("responsabilidades") or []}
        assert extraccion.codigos_casilla_53(por_doc[doc_id]["codigos"]) == esperados
        assert por_doc[doc_id]["estado"] == ("verificado" if esperados else "ausente")


def test_no_sobrescribe_una_hoja_con_datos(kit):
    with pytest.raises(ValueError):
        herramienta.llenar_casilla_53(kit)
