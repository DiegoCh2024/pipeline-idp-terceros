# -*- coding: utf-8 -*-
"""
Enmascarado de la estructura de un PDF: no debe dejar ver ningún dato y sí las etiquetas del formulario.
Todo es sintético.
"""
import os
import re
import sys

import pytest

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(AQUI), "scripts"))
import estructura_sin_datos as est  # noqa: E402
import generar_documentos_sinteticos as gen  # noqa: E402


@pytest.fixture(scope="module")
def palabras():
    return est.vocabulario()


def _linea(texto, palabras, **kw):
    return est.enmascarar_linea(texto, palabras, **kw)


def test_los_digitos_pasan_a_nueve_y_las_letras_a_x(palabras):
    assert _linea("EMPRESA Gómez 000000000 3001234567", palabras, conservadas=set()) == "EMPRESA Xxxxx 999999999 9999999999"
    assert _linea("juan.perez@correo.com", palabras) == "xxxx.xxxxx@xxxxxx.xxx"


def test_se_conservan_los_numeros_de_casilla_y_de_hoja_pero_no_otros_numeros(palabras):
    assert _linea("42. Correo electrónico juan@x.com", palabras) == "42. Correo electrónico xxxx@x.xxx"
    assert _linea("Hoja 4", palabras) == "Hoja 4"
    assert _linea("Zapato 4 cuentas", palabras) == "Xxxxxx 9 xxxxxxx"


def test_las_etiquetas_con_signos_se_leen(palabras):
    assert _linea("5. Número de Identificación Tributaria (NIT) 6. DV", palabras) == \
        "5. Número de Identificación Tributaria (NIT) 6. DV"
    assert _linea("38. País 39. Departamento 40. Ciudad/Municipio", palabras) == \
        "38. País 39. Departamento 40. Ciudad/Municipio"


def test_un_nombre_o_una_razon_social_nunca_se_conservan(palabras):
    for dato in ("VERA RUGELES JUAN CARLOS", "CLINICA EJEMPLO SAS", "Calle 100 # 15-20"):
        enmascarada = _linea(dato, palabras)
        assert set(enmascarada) <= set("Xx9 #-.")


def test_las_etiquetas_por_forma_conservan_lineas_de_casilla_sin_valores(palabras):
    assert _linea("98. Representación especial", palabras, por_forma=True) == "98. Representación especial"
    # con un valor en mayúsculas, no
    assert _linea("98. Representación VERA RUGELES", palabras, por_forma=True) != "98. Representación VERA RUGELES"
    # con dígitos o correo, tampoco
    assert _linea("42. Correo electrónico a@b.com", palabras, por_forma=True) == "42. Correo electrónico x@x.xxx"


def test_conservar_agrega_palabras_de_etiqueta():
    palabras = est.vocabulario(extra=["Zapatero"])
    assert _linea("Zapatero", palabras) == "Zapatero"
    assert _linea("Zapatero", est.vocabulario()) == "Xxxxxxxx"


@pytest.mark.parametrize("tipo", ["juridica", "natural"])
def test_un_documento_sintetico_no_filtra_ningun_dato(tmp_path, tipo):
    verdades = gen.generar(17, 6, str(tmp_path), tipo=tipo)
    vocab = est.vocabulario()
    for v in verdades:
        datos = [v["nit"], v["dv"] + v["nit"], v["correo"], v["telefono"], v["numero_cuenta"], v["direccion"]]
        datos += [r["numero"] for r in v["representantes"]] + [s["numero"] for s in v["socios"]]
        nombres = [v["nombre"], v["titular"]] + [r["nombre_rut"] for r in v["representantes"]] + [s["nombre"] for s in v["socios"]]
        palabras_de_nombre = {w for n in nombres for w in re.findall(r"[A-ZÑ]{4,}", n.upper())}
        for archivo in v["archivos"].values():
            texto, conservadas = est.estructura(str(tmp_path / archivo))
            for dato in datos:
                assert dato not in texto
            for p in palabras_de_nombre:
                # una palabra del nombre solo puede aparecer si coincide con una etiqueta pública del formulario
                if est._base(p) not in vocab and est._base(p) not in est.PALABRAS_DE_ENLACE:
                    assert not re.search(r"" + p + r"", texto.upper()) and p not in [c.upper() for c in conservadas]
            assert not re.search(r"@\S*[A-WYZa-wyz]", texto.split("[Palabras conservadas")[0].replace("x", "").replace("X", "")), archivo
            # ningún dígito distinto de 9 salvo en números de casilla y de hoja
            residuo = re.sub(r"\b\d{1,3}\.", "", texto)
            residuo = re.sub(r"Hoja \d", "", residuo)
            residuo = re.sub(r"Página \d+ de \d+", "", residuo)
            residuo = re.sub(r"\[Estructura sin datos: \d+ página\(s\)", "", residuo)
            assert not re.search(r"[0-8]", residuo), archivo


def test_la_estructura_conserva_lo_que_necesita_el_diagnostico(tmp_path):
    gen.generar(19, 1, str(tmp_path), tipo="juridica")
    texto, _ = est.estructura(str(tmp_path / "SYN-0001_RUT.pdf"))
    for etiqueta in ("Hoja 3", "98. Representación", "100. Tipo de documento", "104. Primer apellido", "53. Código"):
        assert etiqueta in texto
    assert "Hoja 4" in texto or "Hoja 3" in texto


def test_un_pdf_de_imagen_se_reporta_sin_capa_de_texto(tmp_path):
    gen.generar(8, 1, str(tmp_path), degradar="escaneo")
    texto, _ = est.estructura(str(tmp_path / "SYN-0001_BANCO_escaneo.pdf"))
    assert "sin capa de texto" in texto


def test_solo_las_paginas_pedidas(tmp_path):
    gen.generar(19, 1, str(tmp_path), tipo="juridica")
    texto, _ = est.estructura(str(tmp_path / "SYN-0001_RUT.pdf"), paginas={3})
    assert "Página 3 de" in texto and "Página 1 de" not in texto
