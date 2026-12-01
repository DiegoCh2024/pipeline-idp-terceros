# -*- coding: utf-8 -*-
"""Revisión de la asesora del 27 de noviembre de 2026, tarea R08: sensibilidades y denominadores de la exactitud de la vía manual.
Ver docs/plan-cierre-brechas.md."""
import importlib.util
import os

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EVAL = os.path.join(RAIZ, "scripts", "evaluacion")


def _cargar(nombre):
    spec = importlib.util.spec_from_file_location(nombre, os.path.join(EVAL, nombre + ".py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_r08_estado_de_cada_campo_en_la_tabla_de_denominadores():
    se = _cargar("sensibilidad_exactitud")
    assert se.estado_del_campo(verdad_normalizada=None, es_fecha_del_rut=False, fecha_admitida=True) == "ausente_por_construccion"
    assert se.estado_del_campo(verdad_normalizada="X", es_fecha_del_rut=True, fecha_admitida=False) == "excluido_por_regla"
    assert se.estado_del_campo(verdad_normalizada="X", es_fecha_del_rut=True, fecha_admitida=True) == "comparado"
    assert se.estado_del_campo(verdad_normalizada="X", es_fecha_del_rut=False, fecha_admitida=False) == "comparado"


def test_r08_cuenta_los_denominadores_por_documento():
    se = _cargar("sensibilidad_exactitud")
    registros = [("principal", "RUT", "D1", "comparado"), ("principal", "RUT", "D1", "excluido_por_regla"),
                 ("principal", "BANCO", "D2", "ausente_por_construccion"), ("excluido", "RUT", "D3", "comparado")]
    t = se.contar_denominadores(registros, grupos=("principal",))
    assert t["RUT"] == {"documentos": 1, "campos_que_aplican": 2, "ausente_por_construccion": 0, "excluido_por_regla": 1,
                        "comparado": 1}
    assert t["BANCO"]["documentos"] == 1 and t["BANCO"]["ausente_por_construccion"] == 1
    todos = se.contar_denominadores(registros, grupos=("principal", "excluido"))
    assert todos["RUT"]["documentos"] == 2 and todos["RUT"]["comparado"] == 2
