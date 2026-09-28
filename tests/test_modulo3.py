# -*- coding: utf-8 -*-
"""
Pruebas del Módulo 3 (consolidación y cruce entre documentos). Usa
diccionarios ya "parseados" sintéticos — igual que test_camara_comercio.py —
porque estas funciones operan sobre el resultado de la extracción, no sobre
texto ni PDFs.
"""
from idp_terceros import modulo3


# ---------------------------------------------------------------------
# similitud_texto / comparar_campo_texto
# ---------------------------------------------------------------------

def test_similitud_texto_ignora_puntuacion_de_sufijo_societario():
    score = modulo3.similitud_texto("EVENTOS SINTETICOS BETA S.A.S.", "EVENTOS SINTETICOS BETA SAS")
    assert score == 100.0


def test_similitud_texto_ignora_tildes():
    score = modulo3.similitud_texto("José Pérez Gómez", "JOSE PEREZ GOMEZ")
    assert score == 100.0


def test_similitud_texto_none_si_falta_alguno():
    assert modulo3.similitud_texto(None, "algo") is None
    assert modulo3.similitud_texto("algo", "") is None


def test_comparar_campo_texto_discrepancia_real():
    resultado = modulo3.comparar_campo_texto("EMPRESA SINTETICA ALFA S.A.S.", "OTRA EMPRESA DISTINTA S.A.S.", "razon_social")
    assert resultado["coincide"] is False


def test_comparar_campo_texto_falta_un_valor_no_es_discrepancia():
    resultado = modulo3.comparar_campo_texto(None, "ALGUNA EMPRESA S.A.S.", "razon_social")
    assert resultado["coincide"] is None


# ---------------------------------------------------------------------
# comparar_ciiu — comparación exacta de código, no difusa
# ---------------------------------------------------------------------

def test_comparar_ciiu_coincide_pese_a_ceros_a_la_izquierda():
    resultado = modulo3.comparar_ciiu("0621", "621")
    assert resultado["coincide"] is True


def test_comparar_ciiu_no_coincide():
    resultado = modulo3.comparar_ciiu("8230", "4711")
    assert resultado["coincide"] is False


# ---------------------------------------------------------------------
# comparar_titular_cuenta_bancaria — compara contra razón social Y
# representantes, toma el mejor candidato
# ---------------------------------------------------------------------

def test_titular_coincide_con_razon_social():
    resultado = modulo3.comparar_titular_cuenta_bancaria(
        "EMPRESA SINTETICA ALFA SAS", "EMPRESA SINTETICA ALFA S.A.S.", [],
    )
    assert resultado["coincide"] is True


def test_titular_coincide_con_representante_no_con_razon_social():
    representantes = [{"nombre_completo": "JUAN CARLOS PEREZ GOMEZ"}]
    resultado = modulo3.comparar_titular_cuenta_bancaria(
        "JUAN CARLOS PEREZ GOMEZ", "OTRA RAZON SOCIAL SAS", representantes,
    )
    assert resultado["coincide"] is True
    assert "representante" in resultado["mejor_coincidencia_con"]


def test_titular_no_coincide_con_nada_placeholder_de_banco():
    # Caso real encontrado en este proyecto: un banco emitió un certificado
    # con el placeholder "APRECIADO USUARIO" en vez del nombre real.
    resultado = modulo3.comparar_titular_cuenta_bancaria(
        "APRECIADO USUARIO", "SALE & VALE S.A.S.", [],
    )
    assert resultado["coincide"] is False


# ---------------------------------------------------------------------
# consolidar_representantes — dedupe por identificación, luego por nombre
# ---------------------------------------------------------------------

def test_consolidar_representantes_coincide_por_identificacion():
    rut = [{"nombre_completo": "JUAN PEREZ", "numero_identificacion": "123", "tipo_representacion_texto": "REPRS LEGAL PRIN"}]
    cc = [{"nombre": "Juan Perez", "numero_identificacion": "123", "cargo": "Representante Legal"}]
    consolidado = modulo3.consolidar_representantes(rut, cc)
    assert len(consolidado) == 1
    assert consolidado[0]["fuente"] == ["rut", "camara_comercio"]


def test_consolidar_representantes_solo_en_rut():
    rut = [{"nombre_completo": "JUAN PEREZ", "numero_identificacion": "123"}]
    consolidado = modulo3.consolidar_representantes(rut, [])
    assert consolidado[0]["fuente"] == ["rut"]
    assert "_advertencia" in consolidado[0]


def test_consolidar_representantes_solo_en_camara_comercio():
    cc = [{"nombre": "Juan Perez", "numero_identificacion": "123", "cargo": "Suplente"}]
    consolidado = modulo3.consolidar_representantes([], cc)
    assert consolidado[0]["fuente"] == ["camara_comercio"]
    assert "_advertencia" in consolidado[0]


def test_consolidar_representantes_no_fusiona_personas_distintas():
    rut = [{"nombre_completo": "JUAN PEREZ", "numero_identificacion": "123"}]
    cc = [{"nombre": "MARIA LOPEZ", "numero_identificacion": "456", "cargo": "Suplente"}]
    consolidado = modulo3.consolidar_representantes(rut, cc)
    assert len(consolidado) == 2


def test_consolidar_socios_marca_fuente_rut():
    socios = [{"razon_social_o_nombre": "PEDRO GOMEZ"}]
    consolidado = modulo3.consolidar_socios(socios)
    assert consolidado[0]["fuente"] == ["rut"]


# ---------------------------------------------------------------------
# cruzar_documentos — orquestador completo
# ---------------------------------------------------------------------

def _rut_juridica():
    return {
        "tipo_persona": "juridica",
        "campos": {
            "razon_social": {"valor": "EMPRESA SINTETICA ALFA S.A.S."},
            "actividad_principal_codigo": {"valor": "8230"},
        },
        "representantes": [{"nombre_completo": "JUAN PEREZ", "numero_identificacion": "123"}],
        "socios": [],
    }


def test_cruzar_documentos_sin_cc_ni_cb():
    reporte = modulo3.cruzar_documentos(_rut_juridica())
    assert reporte["comparaciones"] == []
    assert reporte["representantes_consolidados"][0]["fuente"] == ["rut"]


def test_cruzar_documentos_con_discrepancia_marca_revision():
    cc = {"campos": {"razon_social": {"valor": "OTRA EMPRESA SAS"}, "ciiu_principal": {"valor": "4711"}}}
    reporte = modulo3.cruzar_documentos(_rut_juridica(), cc)
    assert len(reporte["discrepancias_para_revision"]) == 2


def test_cruzar_documentos_persona_natural_no_consolida_representantes():
    rut_natural = {"tipo_persona": "natural", "campos": {}, "representantes": [], "socios": []}
    reporte = modulo3.cruzar_documentos(rut_natural)
    assert "representantes_consolidados" not in reporte
