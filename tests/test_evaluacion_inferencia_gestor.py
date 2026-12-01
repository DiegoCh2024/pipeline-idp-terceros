# -*- coding: utf-8 -*-
"""Inferencia del tiempo en el nivel del gestor: prueba de signos exacta entre sesiones y su p mínimo alcanzable."""
import importlib.util
import json
import os

import pytest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_spec = importlib.util.spec_from_file_location("inferencia_por_gestor_t",
                                               os.path.join(RAIZ, "scripts", "evaluacion", "inferencia_por_gestor.py"))
ig = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ig)


def test_cuatro_de_cuatro_sesiones_dan_p_bilateral_0125():
    assert ig.p_signos(4, 4) == pytest.approx(0.125)


def test_la_prueba_de_signos_es_simetrica():
    assert ig.p_signos(0, 4) == pytest.approx(0.125)
    assert ig.p_signos(1, 4) == pytest.approx(0.625)
    assert ig.p_signos(2, 4) == pytest.approx(1.0)


def test_con_cuatro_sesiones_el_p_minimo_alcanzable_es_0125():
    assert ig.p_minimo(4) == pytest.approx(0.125)
    assert ig.p_minimo(6) == pytest.approx(0.03125)


def test_hacen_falta_seis_gestores_para_poder_bajar_de_005():
    assert ig.sesiones_minimas(0.05) == 6
    assert ig.p_minimo(ig.sesiones_minimas(0.05) - 1) >= 0.05


def test_el_analisis_lee_las_sesiones_de_la_sensibilidad(tmp_path):
    sens = {"prueba_de_signos_entre_sesiones": {"sesiones": 4, "a_favor_de_la_asistida": 4, "p": 0.125},
            "por_tipo_de_persona": {"natural": {"sesiones": {"sesiones": 4, "a_favor_de_la_asistida": 1}},
                                    "juridica": {"sesiones": {"sesiones": 4, "a_favor_de_la_asistida": 4}}}}
    ruta = tmp_path / "sensibilidad.json"
    ruta.write_text(json.dumps(sens), encoding="utf-8")
    r = ig.analizar(ruta)
    assert r["global"]["p"] == pytest.approx(0.125) and r["global"]["p_minimo_alcanzable"] == pytest.approx(0.125)
    assert r["natural"]["p"] == pytest.approx(0.625) and r["juridica"]["p"] == pytest.approx(0.125)
    assert r["sesiones_minimas_para_alfa"] == 6
    assert not r["global"]["puede_alcanzar_alfa"]
