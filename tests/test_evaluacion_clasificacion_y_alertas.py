# -*- coding: utf-8 -*-
"""G2 (clasificación del tipo de documento) y G7 (alerta de confianza baja en los campos de alto riesgo) sobre el conjunto de
prueba. Datos sintéticos; los informes no traen valores ni códigos de documento."""
import importlib.util
import json
import os
import re
import shutil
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


kit_m = _cargar("armar_kit_g2_t", "armar_kit_medicion.py")
vk = _cargar("verdad_desde_kit_g2_t", "verdad_desde_kit.py")
sys.path.insert(0, os.path.join(RAIZ, "scripts"))
import generar_documentos_sinteticos as gen  # noqa: E402


@pytest.fixture(scope="module")
def conjunto(tmp_path_factory):
    """Seis documentos del kit (dos de cada tipo) con su verdad, y un documento que no es de ninguno de los tres."""
    from openpyxl import load_workbook
    base = tmp_path_factory.mktemp("g2g7")
    kit = str(base / "kit")
    kit_m.armar(kit, 3101, datetime(2026, 10, 18), excluidos_nit=frozenset(), gestores=4)
    pdfs = str(base / "pdfs")
    vk.llenar(kit, carpeta_pdfs=pdfs)
    libro = os.path.join(kit, "3_hoja_de_captura.xlsx")
    wb = load_workbook(libro)
    elegidos, cuenta = set(), {"_RUT": 0, "_CAMARA": 0, "_BANCO": 0}
    for f in wb["Documentos"].iter_rows(min_row=2, values_only=True):
        sufijo = "_" + f[0].rsplit("_", 1)[1]
        if f[2] == "juridica" and cuenta[sufijo] < 2:
            cuenta[sufijo] += 1
            elegidos.add(f[0])
    for hoja in ("Documentos", "Campos_verificados", "Personas_verificadas"):
        ws = wb[hoja]
        for fila in list(ws.iter_rows(min_row=2))[::-1]:
            if fila[0].value and fila[0].value not in elegidos:
                ws.delete_rows(fila[0].row)
    wb.save(libro)
    sel = str(base / "seleccion")
    os.makedirs(sel)
    for d in elegidos:
        shutil.copy2(os.path.join(pdfs, d + ".pdf"), sel)
    otros = str(base / "otros")
    os.makedirs(otros)
    gen.escribir_pdf([["CONTRATO DE ARRENDAMIENTO DE OFICINA", "Entre las partes se acuerda el canon mensual."]],
                     os.path.join(otros, "X001.pdf"))
    return libro, sel, otros


def test_g2_la_cascada_clasifica_cada_documento_y_cuenta_la_matriz(conjunto):
    libro, sel, otros = conjunto
    g2 = _cargar("evaluar_clasificacion_t", "evaluar_clasificacion.py")
    r = g2.evaluar(libro, sel, otros, remuestreos=100)
    m = r["matriz"]
    assert sum(sum(f.values()) for f in m.values()) == 7
    assert m["rut"]["rut"] == 2 and m["camara_comercio"]["camara_comercio"] == 2
    assert m["certificacion_bancaria"]["certificacion_bancaria"] == 2
    assert set(r["por_clase"]) == {"rut", "camara_comercio", "certificacion_bancaria", "otro"}
    assert 0 <= r["f1_macro"] <= 1 and r["documentos"] == 7


def test_g2_el_informe_no_trae_codigos_de_documento(conjunto):
    libro, sel, otros = conjunto
    g2 = _cargar("evaluar_clasificacion_t2", "evaluar_clasificacion.py")
    texto = g2.informe_md(g2.evaluar(libro, sel, otros, remuestreos=100), valido=False)
    assert "Matriz de confusión" in texto and "no es una evaluación válida" in texto.lower()
    assert not re.search(r"MED-\d|X00\d|\d{8,}", texto)


def _json(carpeta, doc, campos, representantes=None):
    with open(os.path.join(carpeta, doc + ".json"), "w", encoding="utf-8") as f:
        json.dump({"campos": {k: {"valor": v, "confianza": c} for k, (v, c) in campos.items()},
                   "representantes": representantes or []}, f)


def test_g7_errores_senalados_carga_de_revision_y_errores_que_pasan(tmp_path):
    from openpyxl import load_workbook
    g7 = _cargar("evaluar_alertas_t", "evaluar_alertas.py")
    oe4 = g7.oe4
    libro = str(tmp_path / "verificacion.xlsx")
    oe4.crear_plantilla(libro)
    wb = load_workbook(libro)
    nit = "900" + "123" + "456"
    for d, tipo in (("D1", "rut"), ("D2", "rut"), ("D3", "certificacion_bancaria"), ("D4", "camara_comercio")):
        wb["Documentos"].append([d, tipo, "juridica", "nativo", ""])
    wb["Campos_verificados"].append(["D1", "nit", nit, "verificado"])
    wb["Campos_verificados"].append(["D1", "dv", "8", "verificado"])
    wb["Campos_verificados"].append(["D2", "nit", nit, "verificado"])
    wb["Campos_verificados"].append(["D2", "dv", "8", "verificado"])
    wb["Campos_verificados"].append(["D3", "numero_cuenta", "1234567890", "verificado"])
    wb["Campos_verificados"].append(["D3", "nombre_titular", "EMPRESA UNO SAS", "verificado"])
    wb["Campos_verificados"].append(["D3", "numero_identificacion_titular", nit, "verificado"])
    wb["Personas_verificadas"].append(["D4", "52" + "111" + "222", "representante"])
    wb["Personas_verificadas"].append(["D4", "52" + "333" + "444", "representante"])
    wb.save(libro)
    carpeta = str(tmp_path / "json")
    os.makedirs(carpeta)
    _json(carpeta, "D1", {"nit": (nit, 0.98), "dv": ("8", 0.98)})                         # bien, sin alerta
    _json(carpeta, "D2", {"nit": ("900123457", 0.98), "dv": ("8", 0.98)})                 # error que pasa sin alerta
    _json(carpeta, "D3", {"numero_cuenta": ("1234567899", 0.65), "nombre_titular": ("EMPRESA UNO SAS", 0.85),
                          "numero_identificacion_titular": (nit, 0.85)})                  # error de cuenta, señalado
    _json(carpeta, "D4", {}, [{"numero_identificacion": "52111222", "confianza": 0.7}])   # una persona bien con alerta y otra faltante
    r = g7.evaluar(libro, carpeta)
    nitf, cuenta, titular, reps = (r["por_campo"][k] for k in ("nit", "numero_cuenta", "titular", "representantes"))
    assert (nitf["casos"], nitf["errores"], nitf["errores_senalados"], nitf["enviados_a_revision"]) == (2, 1, 0, 0)
    assert (cuenta["casos"], cuenta["errores"], cuenta["errores_senalados"], cuenta["enviados_a_revision"]) == (1, 1, 1, 1)
    assert (titular["casos"], titular["errores"], titular["enviados_a_revision"]) == (1, 0, 0)
    assert (reps["casos"], reps["errores"], reps["errores_senalados"], reps["enviados_a_revision"]) == (2, 1, 0, 1)
    assert r["umbral"] == 0.8
    texto = g7.informe_md(r, valido=False)
    assert not re.search(r"D\d\b|\d{8,}", texto)
