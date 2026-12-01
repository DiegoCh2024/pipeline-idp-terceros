# -*- coding: utf-8 -*-
"""Resumen de la marca «¿Incompleto?» y de las observaciones de la hoja de apuntes (resumir_observaciones_sesion.py)."""
import importlib.util
import os

import openpyxl

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_spec = importlib.util.spec_from_file_location(
    "resumir_observaciones_sesion", os.path.join(RAIZ, "scripts", "evaluacion", "resumir_observaciones_sesion.py"))
ros = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ros)

ENCABEZADO = ["N.º", "Par", "Estrato", "Vía", "Gemelo", "Carpeta de documentos", "Tiempo total (mm:ss)"] + [None] * 13 + [
    "¿Incompleto? (sí/no)", "Observaciones"]


def _fila(n, par, via, incompleto, obs):
    f = [n, par, "E1", via, "a", "carpeta", None] + [None] * 13 + [incompleto, obs]
    return f


def _libro(ruta):
    wb = openpyxl.Workbook()
    wb.remove(wb.active)
    for s, filas in (("S01", [_fila(1, "PAR-01", "MANUAL", "no", "Guardado temporal."),
                              _fila(2, "PAR-01", "ASISTIDA", "no", None)]),
                     ("S02", [_fila(1, "PAR-02", "MANUAL", None, None),
                              _fila(2, "PAR-02", "ASISTIDA", "sí", "pregunta algo")])):
        ws = wb.create_sheet(s)
        ws.append([f"Sesión {s}"])
        ws.append(["Fecha de la sesión:"])
        ws.append(["Solo duraciones."])
        ws.append(ENCABEZADO)
        for f in filas:
            ws.append(f)
    wb.save(ruta)


def test_cuenta_la_marca_de_incompleto_y_las_observaciones_por_via(tmp_path):
    ruta = str(tmp_path / "apuntes.xlsx")
    _libro(ruta)
    r = ros.resumir(ruta)
    assert r["manual"]["tramites"] == 2
    assert r["manual"]["incompleto"] == {"no": 1, "sí": 0, "sin marca": 1}
    assert r["asistida"]["incompleto"] == {"no": 1, "sí": 1, "sin marca": 0}
    assert r["manual"]["con_observaciones"] == 1 and r["asistida"]["con_observaciones"] == 1
    assert r["observaciones"][0] == {"sesion": "S01", "tramite": 1, "via": "manual", "texto": "Guardado temporal."}
