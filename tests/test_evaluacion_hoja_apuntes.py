# -*- coding: utf-8 -*-
"""M4: hoja de apuntes de la sesión de medición, generada desde el kit para que el orden, los pares, los gemelos y las carpetas no
se copien a mano. Solo trae duraciones: ninguna columna de hora del día ni de nombre."""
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


kit = _cargar("armar_kit_apuntes_t", "armar_kit_medicion.py")
HOY = datetime(2026, 10, 18)


@pytest.fixture(scope="module")
def hoja(tmp_path_factory):
    from openpyxl import load_workbook
    base = tmp_path_factory.mktemp("apuntes")
    salida_kit = str(base / "kit")
    kit.armar(salida_kit, 3101, HOY, excluidos_nit=frozenset(), gestores=4)
    ha = _cargar("hoja_de_apuntes_t", "hoja_de_apuntes.py")
    ruta = str(base / "apuntes.xlsx")
    ha.generar(salida_kit, ruta)
    asignacion = [f for f in load_workbook(os.path.join(salida_kit, "3_hoja_de_captura.xlsx"))["Asignacion"].iter_rows(min_row=2, values_only=True) if f[0]]
    return load_workbook(ruta), asignacion, ha


def _filas_de_tramite(ws, ha):
    return [f for f in ws.iter_rows(min_row=ha.PRIMERA_FILA, values_only=True) if isinstance(f[0], int)]


def test_hay_una_hoja_por_sesion_con_sus_20_tramites_en_el_orden_de_la_asignacion(hoja):
    wb, asignacion, ha = hoja
    for codigo in ("S01", "S02", "S03", "S04"):
        ws = wb[codigo]
        tramites = _filas_de_tramite(ws, ha)
        assert [t[0] for t in tramites] == list(range(1, 21))
        esperado = []
        for a in sorted((f for f in asignacion if f[0] == codigo), key=lambda f: f[1]):
            esperado += [(a[2], a[3], a[5].upper(), a[6]), (a[2], a[3], a[7].upper(), a[8])]
        assert [(t[1], t[2], t[3], t[4]) for t in tramites] == esperado
        assert all(t[5] == f"1_documentos/{t[1]}_{t[2]}/gemelo_{t[4]}" for t in tramites)


def test_la_pausa_larga_va_despues_del_quinto_par(hoja):
    wb, _, ha = hoja
    ws = wb["S01"]
    filas = list(ws.iter_rows(min_row=ha.PRIMERA_FILA, values_only=True))
    pos = [i for i, f in enumerate(filas) if f[0] and "PAUSA" in str(f[0])]
    assert len(pos) == 1
    assert filas[pos[0] - 1][0] == 10 and filas[pos[0] + 1][0] == 11


def test_las_columnas_de_tiempo_son_texto_para_que_excel_no_convierta_mm_ss_en_horas(hoja):
    wb, _, ha = hoja
    ws = wb["S02"]
    for col in ha.COLUMNAS_DE_TIEMPO:
        celda = ws.cell(row=ha.PRIMERA_FILA, column=col)
        assert celda.number_format == "@"
    assert ws.data_validations.dataValidation, "las celdas de tiempo validan el formato mm:ss"


def test_las_celdas_que_no_aplican_a_la_via_quedan_en_gris(hoja):
    wb, _, ha = hoja
    ws = wb["S03"]
    for fila in ws.iter_rows(min_row=ha.PRIMERA_FILA):
        if not isinstance(fila[0].value, int):
            continue
        via = fila[3].value
        no_aplica = ha.SOLO_ASISTIDA if via == "MANUAL" else ha.SOLO_MANUAL
        for col in no_aplica:
            assert fila[col - 1].fill.fgColor.rgb.endswith(ha.GRIS)


def test_ninguna_columna_pide_hora_del_dia_ni_nombre(hoja):
    wb, _, ha = hoja
    for ws in wb.worksheets:
        for fila in ws.iter_rows(max_row=ha.PRIMERA_FILA - 1, values_only=True):
            for c in fila:
                texto = str(c or "").lower()
                assert "hora de inicio" not in texto and "hora de fin" not in texto and "nombre del gestor" not in texto


def test_el_sus_es_anonimo_y_trae_los_diez_enunciados(hoja):
    wb, _, ha = hoja
    enunciados = [f for f in wb["Cuestionario_SUS"].iter_rows(values_only=True) if isinstance(f[0], int)]
    assert [f[0] for f in enunciados] == list(range(1, 11))
    resp = wb["SUS_respuestas"]
    encabezado = [c.value for c in resp[1]]
    assert encabezado[:12] == ["respondiente", "rol"] + [f"p{i}" for i in range(1, 11)]
    assert "codigo_sesion" not in encabezado
