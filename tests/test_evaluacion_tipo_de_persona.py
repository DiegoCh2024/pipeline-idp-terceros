# -*- coding: utf-8 -*-
"""S-02 (ronda 5): la diferencia de tiempo se informa también por tipo de persona (natural: E1 y E2; jurídica: E3 y E4), con su
intervalo bootstrap, la proporción de pares a favor de la vía asistida y un resumen solo agregado de las sesiones (cuántas
favorecen a la asistida y el rango de sus medianas, sin ninguna fila por sesión). Datos inventados."""
import importlib.util
import os
import sys
from datetime import datetime

import pytest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _cargar(nombre, archivo):
    spec = importlib.util.spec_from_file_location(nombre, os.path.join(RAIZ, "scripts", "evaluacion", archivo))
    modulo = importlib.util.module_from_spec(spec)
    sys.modules[nombre] = modulo
    spec.loader.exec_module(modulo)
    return modulo


kit_m = _cargar("armar_kit_tipo_t", "armar_kit_medicion.py")
ha = _cargar("hoja_de_apuntes_tipo_t", "hoja_de_apuntes.py")
aac = _cargar("apuntes_a_captura_tipo_t", "apuntes_a_captura.py")


@pytest.fixture(scope="module")
def captura(tmp_path_factory):
    """Manual: 1,5 min con soporte en natural y 2,0 en jurídica. Asistida: 0:30 en S01 y 1:00 en las demás sesiones. Así la
    diferencia es 1,0 (S01) o 0,5 en natural, y 1,5 (S01) o 1,0 en jurídica."""
    from openpyxl import load_workbook
    base = tmp_path_factory.mktemp("tipo")
    kit = str(base / "kit")
    kit_m.armar(kit, 3101, datetime(2026, 10, 18), excluidos_nit=frozenset(), gestores=4)
    apuntes = str(base / "apuntes.xlsx")
    ha.generar(kit, apuntes)
    wb = load_workbook(apuntes)
    for codigo in ("S01", "S02", "S03", "S04"):
        for fila in wb[codigo].iter_rows(min_row=ha.PRIMERA_FILA):
            if not isinstance(fila[0].value, int):
                continue
            if fila[3].value == "MANUAL":
                natural = fila[2].value in ("E1", "E2")
                for k, col in enumerate(ha.SOLO_MANUAL):
                    fila[col - 1].value = None if (natural and k == 1) else "0:30"
            else:
                fila[ha.COL_TOTAL - 1].value = "0:30" if codigo == "S01" else "1:00"
            fila[ha.COL_INCOMPLETO - 1].value = "no"
    wb.save(apuntes)
    salida = str(base / "captura.xlsx")
    aac.convertir(kit, apuntes, salida, ajustes={"total_manual_suma_de_secciones": True})
    return salida


def _analizar(captura):
    s = _cargar("sensibilidad_tiempos_tipo_t", "sensibilidad_tiempos.py")
    return s, s.analizar(captura, excluir_sesion="S01", delta=2.0, meta=(1.0, 1.5), remuestreos=200)


def test_cada_tipo_de_persona_tiene_sus_pares_su_mediana_y_su_intervalo(captura):
    _, r = _analizar(captura)
    t = r["por_tipo_de_persona"]
    assert set(t) == {"natural", "juridica"}
    assert t["natural"]["n"] == 20 and t["juridica"]["n"] == 20
    assert t["natural"]["mediana_diferencia"] == pytest.approx(0.5)
    assert t["juridica"]["mediana_diferencia"] == pytest.approx(1.0)
    for g in t.values():
        bajo, alto = g["mediana_diferencia_ic"]
        assert bajo <= g["mediana_diferencia"] <= alto
        assert g["proporcion_que_ahorra"] == 1.0
        assert g["estratos"] in (["E1", "E2"], ["E3", "E4"])


def test_las_sesiones_se_resumen_solo_en_agregado(captura):
    _, r = _analizar(captura)
    s = r["por_tipo_de_persona"]["natural"]["sesiones"]
    assert s == {"sesiones": 4, "a_favor_de_la_asistida": 4, "mediana_minima": pytest.approx(0.5),
                 "mediana_maxima": pytest.approx(1.0)}
    j = r["por_tipo_de_persona"]["juridica"]["sesiones"]
    assert j["mediana_minima"] == pytest.approx(1.0) and j["mediana_maxima"] == pytest.approx(1.5)


def test_el_informe_trae_el_desglose_sin_codigos_de_sesion(captura):
    s, r = _analizar(captura)
    texto = s.informe_md(r, "el gestor dejó de revisar los campos señalados")
    assert "### Por tipo de persona (exploratorio)" in texto
    assert "| Persona natural (E1 y E2) | 20 |" in texto and "| Persona jurídica (E3 y E4) | 20 |" in texto
    for codigo in ("S01", "S02", "S03", "S04"):
        assert codigo not in texto
