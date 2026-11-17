# -*- coding: utf-8 -*-
"""Dos defectos corregidos antes de abrir el conjunto de prueba (decisión del autor, 16 nov 2026; docs/plan-cierre-brechas.md).

C6: el extractor de la certificación bancaria aceptaba un RUT, un certificado de cámara y documentos de otro tipo.
T11: la celda de instalación de Colab no actualizaba el índice de apt, ocultaba sus errores y no fijaba pillow<13."""
import json
import os
import random
import sys
from datetime import datetime

import pytest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "scripts"))
import generar_documentos_sinteticos as gen  # noqa: E402
from idp_terceros import certificacion_bancaria as cb  # noqa: E402

HOY = datetime(2026, 11, 16)


@pytest.fixture(scope="module")
def documentos(tmp_path_factory):
    base = tmp_path_factory.mktemp("c6")
    rng = random.Random(7)
    t = gen.crear_tercero(rng, 1, HOY, "juridica")
    rutas = {}
    for nombre, paginas in (("rut", gen.paginas_rut(t, HOY)), ("camara", gen.paginas_camara(t, HOY, rng)),
                            ("banco", gen.paginas_certificacion(t, HOY))):
        rutas[nombre] = str(base / f"{nombre}.pdf")
        gen.escribir_pdf(paginas, rutas[nombre])
    rutas["contrato"] = str(base / "contrato.pdf")
    gen.escribir_pdf([["CONTRATO DE ARRENDAMIENTO DE OFICINA", "Entre las partes se acuerda un canon mensual de arrendamiento "
                       "pagadero dentro de los cinco primeros dias de cada mes, con un plazo de doce meses prorrogable por "
                       "periodos iguales salvo aviso escrito de cualquiera de las partes con treinta dias de anticipacion."]],
                     rutas["contrato"])
    return rutas


def test_c6_una_certificacion_bancaria_se_sigue_aceptando(documentos):
    assert cb.extraer_certificacion_bancaria(documentos["banco"], fecha_referencia=HOY)["estado"] == "OK"


@pytest.mark.parametrize("documento", ["rut", "camara", "contrato"])
def test_c6_un_documento_de_otro_tipo_no_es_una_certificacion_bancaria(documentos, documento):
    r = cb.extraer_certificacion_bancaria(documentos[documento], fecha_referencia=HOY)
    assert r["estado"] == "DOCUMENTO_NO_VALIDO" and "certificación bancaria" in r["mensaje_usuario"]


@pytest.mark.parametrize("texto, valido", [
    ("BANCO DE EJEMPLO certifica que la empresa tiene una Cuenta de Ahorros No. 123 activa.", True),
    ("Hacemos constar que el titular posee Cta. Corriente número 456 en esta entidad.", True),
    ("Formulario del Registro Único Tributario. Hoja 1. Cuenta de ahorros", False),
    ("CERTIFICADO DE EXISTENCIA Y REPRESENTACIÓN LEGAL. Cámara de Comercio de Bogotá. Cuenta corriente", False),
    ("Contrato de arrendamiento de oficina entre las partes.", False),
])
def test_c6_regla_del_texto_nativo(texto, valido):
    assert (cb.validar_tipo_certificacion(texto, fuente="nativo") is None) is valido


def test_c6_con_ocr_solo_se_rechaza_por_el_encabezado_de_otro_tipo():
    """El OCR de un escaneo puede romper las palabras de la cuenta: con OCR solo se rechaza lo que trae el encabezado de otro tipo."""
    assert cb.validar_tipo_certificacion("C3rt1fica qu3 la cu3nta ...", fuente="ocr") is None
    assert cb.validar_tipo_certificacion("Formulario del Registro Unico Tributario", fuente="ocr") is not None


def _celdas():
    with open(os.path.join(RAIZ, "Pipeline_IDP_Terceros.ipynb"), encoding="utf-8") as f:
        nb = json.load(f)
    return ["".join(c["source"]) for c in nb["cells"] if c["cell_type"] == "code"]


def test_t11_la_instalacion_actualiza_apt_no_oculta_errores_y_fija_pillow():
    instalacion = next(c for c in _celdas() if "apt-get install" in c)
    assert "apt-get update" in instalacion
    assert instalacion.index("apt-get update") < instalacion.index("apt-get install")
    assert "> /dev/null" not in instalacion
    assert "pillow<13" in instalacion
    gradio = next(c for c in _celdas() if "pip install gradio" in c)
    assert "pillow<13" in gradio
