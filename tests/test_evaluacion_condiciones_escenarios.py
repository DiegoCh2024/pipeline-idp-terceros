# -*- coding: utf-8 -*-
"""Verificación externa del borrador 130, punto 1: la condición «número de cuenta equivocado, confianza de lectura, persona
jurídica, transferencia» se ejecuta con dos identificadores (cuenta, en el grupo del Apéndice H, y cuenta_lectura, en el de los
errores críticos), con el mismo resultado. La proporción de la Tabla H4 se informa sobre condiciones distintas: la repetida se
cuenta una vez. El recuento por filas ejecutadas se conserva (test_evaluacion_proporcion_escenarios.py)."""
import importlib.util
import io
import json
import os

import pytest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EVAL = os.path.join(RAIZ, "scripts", "evaluacion")


def _cargar(nombre):
    spec = importlib.util.spec_from_file_location(nombre + "_condiciones", os.path.join(EVAL, nombre + ".py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def _esc(id_, nombre, tipo, confianza, regla, **decision):
    return {"id": id_, "nombre": nombre, "tipo": tipo, "medio": "transferencia", "confianza": confianza, "n": 30,
            "decision": decision, "regla": {regla: 30}}


CUENTA = "Número de cuenta equivocado"


def _escenarios(decision_repetida="revision_humana"):
    return [_esc("limpio", "Sin defecto", "juridica", "—", "todas las condiciones", aprobacion_automatica=30),
            _esc("cuenta", CUENTA, "juridica", "de lectura", "condición de los paquetes", revision_humana=30),
            _esc("cuenta_lectura", CUENTA, "juridica", "de lectura", "condición de los paquetes", **{decision_repetida: 30}),
            _esc("cuenta_lectura", CUENTA, "natural", "de lectura", "puntaje bajo el umbral", revision_humana=30),
            _esc("cuenta_alta", CUENTA, "juridica", "alta (0,95)", "todas las condiciones", aprobacion_automatica=30),
            _esc("lista", "Nombre en la lista", "natural", "—", "coincidencia en la lista", revision_humana=30)]


def test_una_condicion_repetida_se_cuenta_una_vez():
    ea = _cargar("escenarios_alerta_aprobacion")
    p = ea.proporcion_aprobadas(_escenarios())
    assert (p["combinaciones_aprobadas"], p["combinaciones"]) == (1, 4)       # filas ejecutadas, como antes
    assert (p["condiciones_aprobadas"], p["condiciones"]) == (1, 3)
    assert p["porcentaje_condiciones"] == "33,3"
    assert (p["tramites_aprobados_condiciones"], p["tramites_condiciones"]) == (30, 90)
    assert p["repetidas"] == [{"id": "cuenta_lectura", "repite": "cuenta", "nombre": CUENTA, "tipo": "juridica",
                               "medio": "transferencia", "confianza": "de lectura"}]
    assert p["detenidos_condiciones"] == {"condición de los paquetes": 30, "puntaje bajo el umbral": 30}


def test_una_condicion_repetida_con_otro_resultado_no_se_cuenta_en_silencio():
    ea = _cargar("escenarios_alerta_aprobacion")
    with pytest.raises(ValueError, match="cuenta_lectura"):
        ea.proporcion_aprobadas(_escenarios("aprobacion_automatica"))


def test_el_informe_registrado_cuenta_las_condiciones_distintas():
    ea = _cargar("escenarios_alerta_aprobacion")
    r = json.load(io.open(os.path.join(RAIZ, "resultados", "escenarios_alerta_aprobacion.json"), encoding="utf-8"))
    p = ea.proporcion_aprobadas(r["escenarios"])
    assert (p["condiciones_aprobadas"], p["condiciones"], p["porcentaje_condiciones"]) == (4, 29, "13,8")
    assert (p["tramites_aprobados_condiciones"], p["tramites_condiciones"]) == (120, 870)
    assert [x["id"] for x in p["repetidas"]] == ["cuenta_lectura"]
    assert p["detenidos_condiciones"]["condición de los paquetes"] == 360
    md = ea.informe_md(r)
    assert "4 de 29 condiciones distintas (13,8 %)" in md and "120 de 870 trámites" in md
    assert "360 condición de los paquetes" in md
    assert md == io.open(os.path.join(RAIZ, "resultados", "escenarios_alerta_aprobacion.md"), encoding="utf-8").read()
