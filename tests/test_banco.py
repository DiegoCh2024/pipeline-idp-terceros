# -*- coding: utf-8 -*-
"""T2 del plan de cierre de brechas: reconocimiento del banco en la certificación bancaria.

Defectos que corrige: (1) el patrón de Confiar, con IGNORECASE, coincidía con el verbo español «confiar»; (2) se
devolvía el primer banco del orden del diccionario y no el que aparece primero en el documento, de modo que un banco
nombrado en un pie legal podía ganarle al del encabezado. Todos los textos son sintéticos.
"""
import pytest

from idp_terceros.certificacion_bancaria import BANCOS_CONOCIDOS_PATRONES, _extraer_banco

# Una mención natural de cada entidad del catálogo. Si se agrega un banco al catálogo, esta prueba obliga a agregarlo aquí.
MENCION = {
    "BANCOLOMBIA": "Bancolombia S.A. se permite informar",
    "ITAÚ": "Itaú Colombia S.A.",
    "DAVIVIENDA": "Banco Davivienda S.A.",
    "BBVA": "BBVA Colombia",
    "BANCO DE BOGOTÁ": "Banco de Bogotá",
    "BANCO POPULAR": "Banco Popular S.A.",
    "BANCO AGRARIO": "Banco Agrario de Colombia",
    "AV VILLAS": "Banco AV Villas",
    "BANCO CAJA SOCIAL": "Banco Caja Social",
    "SCOTIABANK COLPATRIA": "Scotiabank Colpatria",
    "GNB SUDAMERIS": "Banco GNB Sudameris",
    "BANCO FALABELLA": "Banco Falabella",
    "BANCO PICHINCHA": "Banco Pichincha",
    "BANCOOMEVA": "Bancoomeva",
    "BANCO W": "Banco W S.A.",
    "CONFIAR": "Confiar Cooperativa Financiera",
    "CITIBANK": "Citibank Colombia",
    "BANCO DE OCCIDENTE": "Banco de Occidente",
    "DAVIBANK": "Davibank",
    "BAN100": "Ban100",
    "BANCAMÍA": "Bancamía S.A.",
    "FINANDINA": "Banco Finandina",
    "COOPCENTRAL": "Coopcentral",
    "BANCO SANTANDER": "Banco Santander de Negocios Colombia",
    "BANCO MUNDO MUJER": "Banco Mundo Mujer",
    "MIBANCO": "Mibanco",
    "BANCO SERFINANZA": "Banco Serfinanza",
    "BANCO JP MORGAN": "JP Morgan Colombia",
    "LULO BANK": "Lulo Bank",
    "BANCO BTG PACTUAL": "Banco BTG Pactual",
    "BANCO UNIÓN": "Banco Unión",
    "BANCO CONTACTAR": "Banco Contactar",
    "REVOLUT": "Revolut",
}


def test_la_tabla_de_menciones_cubre_todo_el_catalogo():
    assert set(MENCION) == set(BANCOS_CONOCIDOS_PATRONES)


@pytest.mark.parametrize("canonico", sorted(MENCION))
def test_cada_entidad_del_catalogo_se_reconoce_en_su_forma_canonica(canonico):
    assert _extraer_banco(f"Señores\n{MENCION[canonico]}\nCERTIFICA que la empresa X tiene una cuenta") == canonico


def test_el_verbo_confiar_no_es_el_banco():
    assert _extraer_banco("Puede confiar en que esta información es veraz. Confiar en nosotros es fácil.") is None


def test_confiar_en_mayusculas_como_membrete_si_es_el_banco():
    assert _extraer_banco("CONFIAR\nCERTIFICA que la empresa X tiene una cuenta") == "CONFIAR"


def test_gana_el_banco_del_encabezado_y_no_el_del_pie_legal():
    texto = ("Banco de Bogotá\nCERTIFICACIÓN BANCARIA\nLa empresa X tiene una cuenta de ahorros.\n"
             "Pie legal: este documento no es una garantía de Bancolombia ni de otra entidad.")
    assert _extraer_banco(texto) == "BANCO DE BOGOTÁ"


def test_el_orden_del_diccionario_no_decide():
    # Bancolombia va antes que Banco de Bogotá en el catálogo; aquí el segundo aparece primero en el documento.
    assert _extraer_banco("Banco de Bogotá\n...\nBancolombia") == "BANCO DE BOGOTÁ"
    assert _extraer_banco("Bancolombia\n...\nBanco de Bogotá") == "BANCOLOMBIA"


def test_un_nombre_pegado_a_otra_palabra_no_cuenta():
    assert _extraer_banco("el consultaúl y el multibancaría") is None


def test_sin_banco_conocido_se_conserva_la_plantilla_de_respaldo():
    assert _extraer_banco("Banco Ejemplo S.A. se permite informar que ...") == "BANCO EJEMPLO S.A."
