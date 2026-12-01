# -*- coding: utf-8 -*-
"""Revisión de la asesora del 27 de noviembre de 2026, tarea R01: registro de desviaciones, análisis según su origen y estado de
cada criterio, con las fechas tomadas del repositorio y no de memoria."""
import importlib.util
import os

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EVAL = os.path.join(RAIZ, "scripts", "evaluacion")


def _cargar(nombre):
    spec = importlib.util.spec_from_file_location(nombre, os.path.join(EVAL, nombre + ".py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_r01_formato_de_la_fecha():
    rd = _cargar("registro_desviaciones")
    assert rd.fecha_corta("2026-11-16") == "16-nov-2026"
    assert rd.fecha_corta("2026-10-03") == "3-oct-2026"


def test_r01_sin_registro_no_inventa_una_fecha():
    rd = _cargar("registro_desviaciones")
    assert rd.fecha_de(None) == rd.SIN_FECHA
    assert rd.fecha_de(("2026-11-22", "abc1234")) == "22-nov-2026 (abc1234)"


def test_r01_la_primera_aparicion_en_el_historial_es_un_commit_real():
    rd = _cargar("registro_desviaciones")
    fecha, commit = rd.primer_commit(["--", "scripts/evaluacion/registro_desviaciones.py"]) or (None, None)
    assert fecha is None or (len(fecha) == 10 and len(commit) >= 7)
    assert rd.primer_commit(["-S", "cadena-que-no-existe-en-el-historial-r01", "--", "docs"]) is None
