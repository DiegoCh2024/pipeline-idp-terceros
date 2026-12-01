# -*- coding: utf-8 -*-
"""Revisión de la asesora del 27 de noviembre de 2026, tarea R02: conciliación de los kits y carga de los gemelos. Datos
inventados."""
import importlib.util
import os

import pytest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EVAL = os.path.join(RAIZ, "scripts", "evaluacion")


def _cargar(nombre):
    spec = importlib.util.spec_from_file_location(nombre, os.path.join(EVAL, nombre + ".py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_r02_lee_par_estrato_y_gemelo_de_la_observacion_del_kit():
    cc = _cargar("conciliacion_y_carga")
    assert cc.parsear_observacion("PAR-01 E1 gemelo a") == ("PAR-01", "E1", "a")
    assert cc.parsear_observacion("PAR-40 E4 gemelo b; otra nota") == ("PAR-40", "E4", "b")
    assert cc.parsear_observacion("sin par") is None


def test_r02_diferencias_de_carga_por_estrato():
    cc = _cargar("conciliacion_y_carga")
    pares = [("E1", 10, 10), ("E1", 12, 10), ("E3", 20, 23)]
    r = cc.diferencias_por_estrato(pares)
    assert r["E1"] == {"pares": 2, "mediana": 1.0, "minimo": 0, "maximo": 2, "iguales": 1}
    assert r["E3"] == {"pares": 1, "mediana": -3, "minimo": -3, "maximo": -3, "iguales": 0}


def test_r02_spearman_descriptivo():
    cc = _cargar("conciliacion_y_carga")
    assert cc.spearman([1, 2, 3, 4], [10, 20, 30, 40]) == pytest.approx(1.0)
    assert cc.spearman([1, 2, 3, 4], [4, 3, 2, 1]) == pytest.approx(-1.0)
    assert cc.spearman([1, 1, 1], [1, 2, 3]) is None              # sin variación no hay correlación


def test_r02_tiempo_segun_el_signo_de_la_diferencia_de_carga():
    cc = _cargar("conciliacion_y_carga")
    r = cc.tiempo_por_signo_de_carga([2, 0, -1, 3], [1.0, 0.5, -0.2, 2.0])
    assert r == {"manual_con_mas_carga": {"pares": 2, "mediana_diferencia_de_tiempo": 1.5},
                 "igual_carga": {"pares": 1, "mediana_diferencia_de_tiempo": 0.5},
                 "manual_con_menos_carga": {"pares": 1, "mediana_diferencia_de_tiempo": -0.2}}
