# -*- coding: utf-8 -*-
"""Correcciones finales de la asesora (4 de diciembre de 2026), comentario 84: los escenarios de la Tabla H4 se informan como
proporción de combinaciones de escenario, tipo de persona y medio de pago, con su equivalente en trámites, que no son
independientes."""
import importlib.util
import io
import json
import os

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EVAL = os.path.join(RAIZ, "scripts", "evaluacion")


def _cargar(nombre):
    spec = importlib.util.spec_from_file_location(nombre, os.path.join(EVAL, nombre + ".py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def _esc(id_, n, **decision):
    return {"id": id_, "n": n, "decision": decision}


def test_proporcion_de_combinaciones_y_tramites_equivalentes():
    ea = _cargar("escenarios_alerta_aprobacion")
    escenarios = [_esc("limpio", 30, aprobacion_automatica=30), _esc("a", 30, aprobacion_automatica=30),
                  _esc("b", 30, revision_humana=30), _esc("c", 30, revision_humana=30), _esc("lista", 30, revision_humana=30)]
    p = ea.proporcion_aprobadas(escenarios)
    assert (p["combinaciones_aprobadas"], p["combinaciones"]) == (1, 3)
    assert (p["tramites_aprobados"], p["tramites"]) == (30, 90)
    assert p["porcentaje"] == "33,3"
    assert p["tramites_por_combinacion"] == 30 and p["decision_uniforme"]


def test_decision_no_uniforme_se_reconoce():
    ea = _cargar("escenarios_alerta_aprobacion")
    p = ea.proporcion_aprobadas([_esc("a", 30, aprobacion_automatica=10, revision_humana=20), _esc("b", 30, revision_humana=30)])
    assert (p["combinaciones_aprobadas"], p["tramites_aprobados"]) == (1, 10)
    assert not p["decision_uniforme"]


def test_el_informe_registrado_trae_la_proporcion():
    ea = _cargar("escenarios_alerta_aprobacion")
    r = json.load(io.open(os.path.join(RAIZ, "resultados", "escenarios_alerta_aprobacion.json"), encoding="utf-8"))
    md = ea.informe_md(r)
    assert "4 de 30 (13,3 %)" in md and "120 de 900" in md
    assert md == io.open(os.path.join(RAIZ, "resultados", "escenarios_alerta_aprobacion.md"), encoding="utf-8").read()
