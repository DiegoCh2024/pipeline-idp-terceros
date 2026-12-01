# -*- coding: utf-8 -*-
"""Revisión de la asesora del 27 de noviembre de 2026, tarea R16: el diccionario de campos coincide con el código."""
import importlib.util
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "src"))
sys.path.insert(0, os.path.join(RAIZ, "scripts"))


def _dc():
    spec = importlib.util.spec_from_file_location("dc_r16", os.path.join(RAIZ, "scripts", "evaluacion", "diccionario_campos.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def _propiedades(esquema, ruta):
    nodo = esquema
    for parte in ruta.split("."):
        nodo = nodo["properties"][parte]
    return nodo


def test_r16_cada_campo_critico_de_la_evaluacion_esta_en_el_diccionario():
    dc = _dc()
    import evaluar_oe4 as oe4
    en_diccionario = {(f["documento"], f["codigo"]) for f in dc.CAMPOS}
    for tipo, campos in oe4.CAMPOS_CRITICOS.items():
        for campo in campos:
            assert (tipo, campo) in en_diccionario


def test_r16_cada_salida_nombrada_existe_en_el_esquema_del_paquete():
    dc = _dc()
    from idp_terceros.paquetes import ESQUEMAS_PAQUETES
    nombres = {"listas": "listas_restrictivas", "erp": "erp"}
    for f in dc.CAMPOS:
        for paquete, ruta in f["salida"]:
            _propiedades(ESQUEMAS_PAQUETES[nombres[paquete]], ruta)       # KeyError si la ruta no existe


def test_r16_regla_de_comparacion_sale_de_la_evaluacion():
    dc = _dc()
    assert dc.regla("nit") == "solo los dígitos"
    assert dc.regla("correo_electronico") == "en minúsculas"
    assert dc.regla("fecha_expedicion") == "fecha con guiones"
    assert dc.regla("ciudad") == "texto normalizado (sin tildes, mayúsculas, sin signos)"
