# -*- coding: utf-8 -*-
"""Campos de lista del conjunto de prueba (AJ-01 y AJ-10 del plan de ajustes del borrador 40): la casilla 53 del RUT se transcribe
en la hoja Responsabilidades_verificadas, una fila por RUT, y se evalúa como conjunto de códigos; los representantes y socios se
evalúan como conjunto de números de identificación. El orden no importa. Datos inventados."""
import importlib.util
import json
import os
import sys

import pytest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _cargar(nombre, archivo):
    spec = importlib.util.spec_from_file_location(nombre, os.path.join(RAIZ, "scripts", "evaluacion", archivo))
    modulo = importlib.util.module_from_spec(spec)
    sys.modules[nombre] = modulo
    spec.loader.exec_module(modulo)
    return modulo


prep = _cargar("preparar_verificacion_l", "preparar_verificacion.py")
val = _cargar("validar_verificacion_l", "validar_verificacion.py")
ev = _cargar("evaluar_extraccion_l", "evaluar_extraccion.py")
oe4 = ev.oe4

INVENTARIO = {"documentos": [
    {"id": "D101", "tipo": "rut", "formato": "nativo", "tipo_persona": "juridica", "conjunto": "reservado"},
    {"id": "D102", "tipo": "cc", "formato": "nativo", "tipo_persona": "juridica", "conjunto": "reservado"},
    {"id": "D103", "tipo": "rut", "formato": "nativo", "tipo_persona": "natural", "conjunto": "reservado"},
]}


def _hoja(ruta):
    from openpyxl import load_workbook
    return oe4.leer_hoja(load_workbook(ruta), "Responsabilidades_verificadas")


def test_la_plantilla_trae_una_fila_pendiente_de_casilla_53_por_cada_rut(tmp_path):
    ruta = str(tmp_path / "v.xlsx")
    prep.preparar(INVENTARIO, ruta, "reservado", "2026-11-17")
    filas = _hoja(ruta)
    assert [(f["doc_id"], f["estado"]) for f in filas] == [("D101", "pendiente"), ("D103", "pendiente")]
    assert set(filas[0]) == {"doc_id", "codigos", "estado"}


def test_codigos_se_leen_sin_importar_orden_ni_separador():
    assert ev.codigos_casilla_53("7, 5 ;14") == {"05", "07", "14"}
    assert ev.codigos_casilla_53(None) == set()
    with pytest.raises(ValueError):
        ev.codigos_casilla_53("05, R-99")


def _datos(filas_53):
    return {"Documentos": [{"doc_id": "D101", "tipo_documento": "rut", "tipo_persona": "juridica", "fuente": "nativo"},
                           {"doc_id": "D102", "tipo_documento": "camara_comercio", "tipo_persona": "juridica",
                            "fuente": "nativo"}],
            "Responsabilidades_verificadas": filas_53}


def test_el_validador_exige_la_casilla_53_de_cada_rut():
    assert val.validar_casilla_53(_datos([{"doc_id": "D101", "codigos": "05, 14", "estado": "verificado"}])) == ([], 0)
    errores, pendientes = val.validar_casilla_53(_datos([{"doc_id": "D101", "codigos": None, "estado": "pendiente"}]))
    assert pendientes == 1 and errores
    assert val.validar_casilla_53(_datos([]))[0]                                              # falta el RUT
    assert val.validar_casilla_53(_datos([{"doc_id": "D101", "codigos": "05, X1", "estado": "verificado"}]))[0]
    assert val.validar_casilla_53(_datos([{"doc_id": "D101", "codigos": "05", "estado": "ausente"}]))[0]
    assert val.validar_casilla_53(_datos([{"doc_id": "D101", "codigos": None, "estado": "ausente"}])) == ([], 0)
    assert val.validar_casilla_53(_datos([{"doc_id": "D101", "codigos": "05", "estado": "verificado"},
                                          {"doc_id": "D102", "codigos": "05", "estado": "verificado"}]))[0]  # no es un RUT
    assert val.validar_casilla_53({"Documentos": []}) == ([], 0)                              # plantilla sin la hoja


def test_listas_cuentan_aciertos_sobrantes_y_faltantes_sin_importar_el_orden():
    documentos = [{"doc_id": "D1", "tipo_documento": "rut", "fuente": "nativo"},
                  {"doc_id": "D2", "tipo_documento": "rut", "fuente": "nativo"},
                  {"doc_id": "D3", "tipo_documento": "rut", "fuente": "nativo"}]
    gold = {"D1": {"05", "07", "14"}, "D2": {"05"}, "D3": set()}
    pred = {"D1": {"14", "05", "42"}, "D2": {"05"}, "D3": set()}      # D1: 2 aciertos, 1 sobrante, 1 faltante; D3 no aplica
    m = ev.evaluar_lista(documentos, gold, pred, remuestreos=50)[("rut", "nativo")]
    assert (m["documentos"], m["esperados"], m["extraidos"], m["aciertos"]) == (2, 4, 4, 3)
    assert m["precision"] == pytest.approx(0.75) and m["recall"] == pytest.approx(0.75) and m["f1"] == pytest.approx(0.75)
    assert m["f1_ic"][0] <= m["f1"] <= m["f1_ic"][1]


def test_de_punta_a_punta_el_informe_trae_las_listas_sin_valores(tmp_path):
    from openpyxl import load_workbook
    ruta = str(tmp_path / "v.xlsx")
    prep.preparar({"documentos": INVENTARIO["documentos"][:2]}, ruta, "reservado", "2026-11-17")
    wb = load_workbook(ruta)
    for fila in wb["Campos_verificados"].iter_rows(min_row=2):
        fila[2].value, fila[3].value = "X", "verificado"
    for fila in wb["Responsabilidades_verificadas"].iter_rows(min_row=2):
        fila[1].value, fila[2].value = "05, 07", "verificado"
    wb["Personas_verificadas"].append(["D101", "79111222", "representante"])
    wb["Personas_verificadas"].append(["D102", "79111222", "representante"])
    wb["Personas_verificadas"].append(["D102", "52333444", "suplente"])
    wb.save(ruta)
    carpeta = tmp_path / "json"
    carpeta.mkdir()
    (carpeta / "D101.json").write_text(json.dumps({
        "campos": {}, "responsabilidades": [{"codigo": "05"}, {"codigo": "07"}],
        "representantes": [{"numero_identificacion": "79111222"}]}), encoding="utf-8")
    (carpeta / "D102.json").write_text(json.dumps({
        "campos": {}, "representantes": [{"numero_identificacion": "79111222"}]}), encoding="utf-8")
    salida = tmp_path / "informe.md"
    assert ev.main([ruta, str(carpeta), "--sin-congelamiento", "--salida", str(salida),
                    "--inventario", str(tmp_path / "no.yaml")]) == 0
    texto = salida.read_text(encoding="utf-8")
    assert "## Campos de lista" in texto and "Casilla 53" in texto and "Representantes y socios" in texto
    assert "79111222" not in texto and "52333444" not in texto
    assert "micro" in texto
