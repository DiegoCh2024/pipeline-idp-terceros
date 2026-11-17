# -*- coding: utf-8 -*-
"""Tamaño del conjunto de prueba: semiamplitud del intervalo de Wilson según el número de documentos."""
import importlib.util
import json
import os

import pytest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_spec = importlib.util.spec_from_file_location(
    "tamano_conjunto_prueba", os.path.join(RAIZ, "scripts", "evaluacion", "tamano_conjunto_prueba.py"))
tam = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(tam)


def test_semiamplitud_valor_conocido():
    # Wilson con p = 0,90 y n = 100: de 0,8256 a 0,9448 (calculado a mano con z = 1,959964)
    assert tam.semiamplitud_wilson(0.90, 100) == pytest.approx((0.94477 - 0.82563) / 2, abs=2e-4)


def test_semiamplitud_coincide_con_el_intervalo_de_wilson_del_proyecto():
    _e = importlib.util.spec_from_file_location("estadistica_t", os.path.join(RAIZ, "scripts", "evaluacion", "estadistica.py"))
    est = importlib.util.module_from_spec(_e)
    _e.loader.exec_module(est)
    bajo, alto = est.wilson(90, 100)
    assert tam.semiamplitud_wilson(0.90, 100) == pytest.approx((alto - bajo) / 2, abs=1e-9)


def test_semiamplitud_baja_con_n():
    anchos = [tam.semiamplitud_wilson(0.90, n) for n in (30, 50, 100, 200, 500)]
    assert anchos == sorted(anchos, reverse=True)


def test_minimo_es_el_primer_n_que_cumple():
    n = tam.minimo_para(0.90, 0.05)
    assert tam.semiamplitud_wilson(0.90, n) <= 0.05 < tam.semiamplitud_wilson(0.90, n - 1)


def test_escribe_informe_y_json(tmp_path):
    salida = tmp_path / "tamano.md"
    tam.main(["--salida", str(salida)])
    datos = json.loads(salida.with_suffix(".json").read_text(encoding="utf-8"))
    assert datos["p_supuesta"] == 0.90 and datos["minimo_para_semiamplitud"]["0.05"] == tam.minimo_para(0.90, 0.05)
    assert any(f["n"] == 500 for f in datos["tabla"])
    assert "Semiamplitud" in salida.read_text(encoding="utf-8")
