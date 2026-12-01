# -*- coding: utf-8 -*-
"""Análisis de concentración al cierre del mes con una tabla de conteos por día y un mes observado solo en parte (F-03).

El diagnóstico va del 1 de abril al 2 de octubre de 2026: octubre solo está observado en sus dos primeros días. Si se tratara
como un mes completo, sus últimos siete días contarían como días sin trámites y la proporción esperada sería la de 31 días."""
import importlib.util
import io
import os
from datetime import date

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_spec = importlib.util.spec_from_file_location(
    "analizar_concentracion_c", os.path.join(RAIZ, "scripts", "evaluacion", "analizar_concentracion.py"))
ac = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ac)


def test_lee_una_tabla_de_fecha_y_numero_de_tramites(tmp_path):
    ruta = tmp_path / "conteos.csv"
    io.open(ruta, "w", encoding="utf-8").write("fecha_inicio,tramites\n2026-09-28,3\n2026-09-01,2\n2026-09-02,0\n")
    fechas = ac.leer_fechas(str(ruta), conteo="tramites")
    assert sorted(fechas) == [date(2026, 9, 1)] * 2 + [date(2026, 9, 28)] * 3


def test_un_mes_observado_en_parte_usa_solo_sus_dias_observados():
    fechas = [date(2026, 10, 1), date(2026, 10, 2)]
    r = ac.analizar(fechas, desde=date(2026, 4, 1), hasta=date(2026, 10, 2))
    octubre = r["por_mes"]["ultimos_7_dias"][0]
    # Los últimos siete días de octubre no se observaron: no hay nada que esperar en ellos
    assert octubre["esperada"] == 0 and octubre["dias_del_mes"] == 2 and octubre["dias_en_la_ventana"] == 0
    assert r["global"]["ultimos_7_dias"]["esperados_dentro"] == 0


def test_un_mes_completo_no_cambia_con_el_periodo():
    fechas = [date(2026, 9, d) for d in (1, 10, 25, 28, 30)]
    sin_periodo = ac.analizar(fechas)["por_mes"]["ultimos_7_dias"][0]
    con_periodo = ac.analizar(fechas, desde=date(2026, 4, 1), hasta=date(2026, 10, 2))["por_mes"]["ultimos_7_dias"][0]
    assert sin_periodo["esperada"] == con_periodo["esperada"] == 7 / 30


def test_rechaza_fechas_fuera_del_periodo_observado():
    import pytest
    with pytest.raises(ValueError):
        ac.analizar([date(2026, 10, 5)], desde=date(2026, 4, 1), hasta=date(2026, 10, 2))
