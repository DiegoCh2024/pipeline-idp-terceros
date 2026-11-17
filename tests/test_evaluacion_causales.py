# -*- coding: utf-8 -*-
"""Tabla G10: detección de las causales de rechazo con casos sintéticos sembrados, pasados por el flujo real del prototipo
congelado (carga del RUT, de la cámara de comercio y de la certificación bancaria). Ningún dato real."""
import importlib.util
import json
import os
import re
import sys
from datetime import datetime

import pytest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _cs():
    spec = importlib.util.spec_from_file_location("causales_sembradas_t", os.path.join(RAIZ, "scripts", "evaluacion", "causales_sembradas.py"))
    modulo = importlib.util.module_from_spec(spec)
    sys.modules["causales_sembradas_t"] = modulo
    spec.loader.exec_module(modulo)
    return modulo


def test_un_pdf_protegido_con_clave_no_se_abre_sin_ella(tmp_path):
    cs = _cs()
    ruta = str(tmp_path / "protegido.pdf")
    cs.escribir_pdf_protegido([["Linea de prueba", "Otra linea"]], ruta, clave_usuario="clave-de-prueba")
    import pdfplumber
    with pytest.raises(Exception) as error:
        with pdfplumber.open(ruta) as pdf:
            pdf.pages[0].extract_text()
    # pdfplumber envuelve el error de pdfminer; el prototipo revisa el nombre de la causa original
    causa = error.value.args[0] if error.value.args else error.value
    assert type(causa).__name__ == "PDFPasswordIncorrect"
    with pdfplumber.open(ruta, password="clave-de-prueba") as pdf:
        assert "Linea de prueba" in pdf.pages[0].extract_text()


@pytest.fixture(scope="module")
def resultado(tmp_path_factory):
    cs = _cs()
    return cs.ejecutar(casos_por_causal=3, semilla=11, hoy=datetime(2026, 11, 16), carpeta=str(tmp_path_factory.mktemp("causales")))


def test_los_casos_limpios_pasan_todo_el_flujo(resultado):
    limpios = resultado["por_causal"]["Trámite limpio (control)"]
    assert limpios["casos"] == 3 and limpios["detectados"] == 0


@pytest.mark.parametrize("causal", ["Documento vencido", "Documento en blanco o de otro proveedor", "Archivo protegido con clave",
                                    "Documento de otro tipo", "NIT distinto entre documentos"])
def test_cada_causal_se_siembra_y_se_cuenta(resultado, causal):
    r = resultado["por_causal"][causal]
    assert r["casos"] == 3 and 0 <= r["detectados"] <= 3
    assert set(r["por_documento"]) <= {"RUT", "Certificado de cámara", "Certificación bancaria"}


def test_el_listado_incompleto_de_representantes_sale_de_los_casos_sembrados_del_apendice_k(resultado):
    r = resultado["por_causal"]["Listado incompleto de representantes"]
    assert r["fuente"].startswith("docs/resultados_sembrados") and r["casos"] > 0 and r["detectados"] == r["casos"]


def test_el_informe_no_trae_ningun_valor_de_documento(resultado, tmp_path):
    cs = _cs()
    texto = cs.informe_md(resultado)
    assert "Causal" in texto and "Recall" in texto
    assert not re.search(r"\d{8,}", texto), "ningún NIT, cédula ni cuenta"
    assert not re.search(r"\d{8,}", json.dumps(resultado))
