# -*- coding: utf-8 -*-
"""El escáner de privacidad no cuenta como dato personal un identificador de publicación (DOI o URN): identifica una obra, no a
una persona. Ya lo hacía con los Word del informe; ahora también con los archivos de texto y con el historial.

Los números se arman al correr la prueba para que este archivo no tenga cifras largas que el propio escáner del árbol encuentre."""
import importlib.util
import os

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
spec = importlib.util.spec_from_file_location("esc_ident", os.path.join(RAIZ, "scripts", "privacidad", "escanear_historial.py"))
esc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(esc)

DOI = "https://doi.org/10.1201/" + "9" * 13 + "-12"
DOI_CORTO = "https://doi.org/10.1214/aoms/" + "1" * 10
URN = "https://urn.fi/URN:NBN:fi:jyu-" + "2" * 12


def test_un_doi_en_un_archivo_de_texto_no_es_un_dato_personal():
    assert esc.tipos_en_linea(f"Capítulo con DOI {DOI} y páginas", set()) == []
    assert esc.tipos_en_linea(f'"Statistics, 33(3), 1065–1076. {DOI_CORTO}",', set()) == []


def test_un_urn_no_es_un_dato_personal():
    assert esc.tipos_en_linea(f"dirección permanente {URN}, que no se pudo comprobar", set()) == []
    assert esc.tipos_en_linea("URN:NBN:fi:jyu-" + "3" * 12, set()) == []


def test_un_numero_fuera_del_identificador_se_sigue_detectando():
    cuenta = "4" * 12
    assert esc.tipos_en_linea(f"cuenta {cuenta} citada en {DOI}", set()) == ["cuenta"]
