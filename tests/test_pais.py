# -*- coding: utf-8 -*-
"""T1 del plan de cierre de brechas: la detección de país solo mira las zonas que identifican al titular.

Defecto que corrige: la detección se aplicaba al texto completo de la cámara de comercio, de modo que una sociedad
colombiana cuya situación de control mencionara una matriz «domiciliada en la República de Panamá» se rechazaba como
PAIS_NO_SOPORTADO. Todos los textos son sintéticos.
"""
import os
import random
import sys
from datetime import date

import pytest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "scripts"))
import generar_documentos_sinteticos as gen  # noqa: E402

from idp_terceros.rut import detectar_pais_extranjero  # noqa: E402
from idp_terceros.camara_comercio import extraer_camara_comercio  # noqa: E402
from idp_terceros.rut import extraer_rut  # noqa: E402

HOY = date(2026, 10, 1)
CONTROL_PANAMA = [
    "SITUACIÓN DE CONTROL Y GRUPO EMPRESARIAL",
    "La sociedad es subordinada de la sociedad matriz Inversiones Ejemplo S.A., domiciliada en la República de Panamá.",
]


def _tercero(semilla=3, tipo="juridica"):
    rng = random.Random(semilla)
    return gen.crear_tercero(rng, 0, HOY, tipo=tipo), rng


def _pdf_camara(tmp_path, extra_al_final=None, primera_linea=None):
    t, rng = _tercero()
    paginas = gen.paginas_camara(t, HOY, rng)
    if primera_linea:
        paginas[0][0] = primera_linea
    if extra_al_final:
        paginas[0] = paginas[0] + extra_al_final
    ruta = str(tmp_path / "cc.pdf")
    gen.escribir_pdf(paginas, ruta)
    return ruta


def _pdf_rut(tmp_path, linea_extra=None):
    t, _ = _tercero()
    paginas = gen.paginas_rut(t, HOY)
    if linea_extra:
        paginas[0] = paginas[0] + [linea_extra]
    ruta = str(tmp_path / "rut.pdf")
    gen.escribir_pdf(paginas, ruta)
    return ruta


# ---------------------------------------------------------------------------------------------
# Función de detección con zona
# ---------------------------------------------------------------------------------------------

def test_sin_zona_se_conserva_el_comportamiento_anterior():
    assert detectar_pais_extranjero("sociedad domiciliada en la República de Panamá") == "PANAMÁ"


def test_camara_la_matriz_extranjera_en_situacion_de_control_no_cuenta():
    texto = "Cámara de Comercio de Bogotá\nRazón Social: X S.A.S.\nDomicilio principal: Bogotá\nOBJETO SOCIAL\nvarios\n" + "\n".join(CONTROL_PANAMA)
    assert detectar_pais_extranjero(texto, zona="camara") is None


def test_camara_un_pais_en_el_encabezado_si_cuenta():
    texto = "REPÚBLICA DE PANAMÁ - Registro Público\nCERTIFICADO DE EXISTENCIA\nRazón Social: X S.A.\nDomicilio principal: Ciudad de Panamá"
    assert detectar_pais_extranjero(texto, zona="camara") == "PANAMÁ"


def test_rut_la_linea_de_matriz_no_cuenta_pero_el_pais_del_titular_si():
    con_matriz = "IDENTIFICACIÓN\n5. NIT 900123456\nUBICACIÓN\n38. País COLOMBIA\n97. Matriz extranjera\nRepública de Panamá"
    assert detectar_pais_extranjero(con_matriz, zona="rut") is None
    titular_extranjero = "IDENTIFICACIÓN\n5. NIT 900123456\nUBICACIÓN\n38. País República del Ecuador"
    assert detectar_pais_extranjero(titular_extranjero, zona="rut") == "ECUADOR"


def test_certificacion_un_pais_lejos_del_encabezado_no_cuenta():
    relleno = "Texto de la certificación. " * 120
    texto = "Banco Ejemplo\nCERTIFICA que la empresa X\n" + relleno + "\nFilial de una entidad de la República de Panamá"
    assert detectar_pais_extranjero(texto, zona="certificacion") is None
    assert detectar_pais_extranjero("Banco de la República de Chile\n" + relleno, zona="certificacion") == "CHILE"


def test_zona_desconocida_falla_con_claridad():
    with pytest.raises(ValueError):
        detectar_pais_extranjero("texto", zona="otra")


# ---------------------------------------------------------------------------------------------
# Orquestadores de punta a punta con PDF sintético
# ---------------------------------------------------------------------------------------------

def test_orquestador_camara_a_colombiana_con_matriz_en_panama_no_se_rechaza(tmp_path):
    resultado = extraer_camara_comercio(_pdf_camara(tmp_path, extra_al_final=CONTROL_PANAMA))
    assert resultado["estado"] != "PAIS_NO_SOPORTADO", resultado.get("mensaje_usuario")


def test_orquestador_camara_b_certificado_de_otro_pais_se_rechaza(tmp_path):
    resultado = extraer_camara_comercio(_pdf_camara(tmp_path, primera_linea="REPÚBLICA DE PANAMÁ - Registro Público de Sociedades"))
    assert resultado["estado"] == "PAIS_NO_SOPORTADO"
    assert resultado["pais_detectado"] == "PANAMÁ"


def test_orquestador_rut_c_matriz_extranjera_en_la_casilla_97_no_se_rechaza(tmp_path):
    resultado = extraer_rut(_pdf_rut(tmp_path, "97. Matriz o controlante: sociedad domiciliada en la República de Panamá"))
    assert resultado["estado"] != "PAIS_NO_SOPORTADO", resultado.get("mensaje_usuario")
