# -*- coding: utf-8 -*-
"""Cota de la concordancia de lo guardado en la plataforma (verificación del borrador 121, punto 2.5).

La concordancia de la vía manual (285 de 377) se midió con el formulario impreso. De sus 92 vacíos, los 16 revisados en pantalla
estaban guardados en la plataforma y coincidían con la verdad (a1_persistencia), y los 76 restantes no se revisaron. Lo guardado en
la plataforma coincide entonces en al menos 285 + 16 campos, y a lo sumo en todos.
"""
import importlib.util
import os

import pytest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _cp():
    spec = importlib.util.spec_from_file_location("cota_plataforma_t", os.path.join(RAIZ, "scripts", "evaluacion",
                                                                                   "cota_concordancia_plataforma.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


GLOBAL = {"campos": 377, "correctos": 285, "omisiones": 92, "distintos": 0}
A1 = {"vacio|correcto": 16, "con_valor|correcto": 10}
R07 = {"vacío en el impreso, guardado en la plataforma": 16, "vacío en el impreso, sin revisar en pantalla": 76}


def test_cota_suma_los_vacios_verificados_a_los_correctos_del_impreso():
    r = _cp().cota(GLOBAL, A1, R07)
    assert (r["cota_inferior"], r["cota_superior"], r["campos"], r["sin_verificar"]) == (301, 377, 377, 76)
    assert r["proporcion_inferior"] == pytest.approx(301 / 377)


def test_un_vacio_guardado_con_otro_valor_no_suma():
    a1 = {"vacio|correcto": 15, "vacio|distinto": 1}
    r = _cp().cota(GLOBAL, a1, R07)
    assert r["cota_inferior"] == 300


def test_los_vacios_deben_cuadrar_con_las_omisiones():
    r07 = {"vacío en el impreso, guardado en la plataforma": 16, "vacío en el impreso, sin revisar en pantalla": 70}
    with pytest.raises(AssertionError):
        _cp().cota(GLOBAL, A1, r07)


def test_con_los_resultados_registrados():
    m = _cp()
    r = m.cota_desde_resultados()
    assert (r["cota_inferior"], r["campos"], r["sin_verificar"]) == (301, 377, 76)


def test_diferencia_con_el_prototipo_frente_a_lo_guardado():
    # el prototipo acertó los 377; frente a lo guardado en la plataforma, su ventaja va de 0 (si los 76 estaban guardados) a
    # 76/377 (si ninguno lo estaba)
    g = dict(GLOBAL, prototipo_correctos=377)
    r = _cp().cota(g, A1, R07)
    assert r["diferencia_maxima"] == pytest.approx(76 / 377)
    assert r["diferencia_minima"] == pytest.approx(0)


def test_la_diferencia_registrada_es_de_0_202_como_maximo():
    r = _cp().cota_desde_resultados()
    assert round(r["diferencia_maxima"], 3) == 0.202
