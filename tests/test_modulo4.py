# -*- coding: utf-8 -*-
"""
Pruebas del Módulo 4 (score de confiabilidad y enrutamiento). Usa
diccionarios sintéticos, igual que los demás tests de este proyecto.
"""
from idp_terceros import modulo4


def _campo(valor, categoria="A", confianza=0.95):
    return {"valor": valor, "categoria": categoria, "confianza": confianza}


def _rut_juridica_completo():
    return {
        "tipo_persona": "juridica",
        "estado_actual": [], "representantes": [], "socios": [],
        "campos": {
            "nit": _campo("000000000"),
            "razon_social": _campo("EMPRESA SINTETICA ALFA S.A.S."),
        },
    }


# ---------------------------------------------------------------------
# confianza_ocr_promedio_ponderada
# ---------------------------------------------------------------------

def test_confianza_pondera_categoria_a_mas_que_b():
    resultado = {"campos": {
        "campo_a": _campo("x", categoria="A", confianza=1.0),
        "campo_b": _campo("y", categoria="B", confianza=0.0),
    }}
    # peso A=2, peso B=1 -> (2*1.0 + 1*0.0) / 3 = 0.666...
    assert round(modulo4.confianza_ocr_promedio_ponderada(resultado), 2) == 0.67


def test_confianza_none_sin_campos():
    assert modulo4.confianza_ocr_promedio_ponderada(None, {"campos": {}}) is None


def test_confianza_combina_varios_resultados():
    rut = {"campos": {"nit": _campo("1", confianza=1.0)}}
    cc = {"campos": {"razon_social": _campo("2", confianza=0.5)}}
    assert modulo4.confianza_ocr_promedio_ponderada(rut, cc) == 0.75


# ---------------------------------------------------------------------
# completitud_documental
# ---------------------------------------------------------------------

def test_completitud_natural_sin_camara_de_comercio_no_se_desploma():
    # Caso más común (ficha 1.1): persona natural correctamente sin Cámara de Comercio.
    rut_natural = {"tipo_persona": "natural"}
    completitud = modulo4.completitud_documental(rut_natural, resultado_cc=None, medio_pago="tarjeta_credito")
    assert completitud > 0.7  # no debe capar a la mitad por un documento que ni siquiera aplica


def test_completitud_juridica_sin_camara_de_comercio_si_baja_fuerte():
    # Cámara de Comercio es obligatoria para jurídica -- su ausencia sí debe pesar mucho.
    rut_juridica = {"tipo_persona": "juridica", "estado_actual": [], "representantes": [], "socios": []}
    completitud = modulo4.completitud_documental(rut_juridica, resultado_cc=None, medio_pago="tarjeta_credito")
    assert completitud <= 0.5


def test_completitud_juridica_completa_con_cc_es_1():
    rut_juridica = {"tipo_persona": "juridica", "estado_actual": [], "representantes": [], "socios": []}
    cc_ok = {"estado": "OK"}
    completitud = modulo4.completitud_documental(rut_juridica, resultado_cc=cc_ok, medio_pago="tarjeta_credito")
    assert completitud == 1.0


def test_completitud_certificacion_bancaria_solo_cuenta_con_transferencia():
    rut_juridica = {"tipo_persona": "juridica", "estado_actual": [], "representantes": [], "socios": []}
    cc_ok = {"estado": "OK"}
    con_tarjeta = modulo4.completitud_documental(rut_juridica, cc_ok, resultado_cb=None, medio_pago="tarjeta_credito")
    con_transferencia_sin_cb = modulo4.completitud_documental(rut_juridica, cc_ok, resultado_cb=None, medio_pago="transferencia")
    assert con_tarjeta == 1.0
    assert con_transferencia_sin_cb < 1.0


# ---------------------------------------------------------------------
# resultado_cruce_score
# ---------------------------------------------------------------------

def test_cruce_score_none_sin_reporte():
    assert modulo4.resultado_cruce_score(None) is None


def test_cruce_score_promedia_comparaciones_con_score():
    reporte = {"comparaciones": [{"score": 100.0}, {"score": 50.0}, {"coincide": True}]}
    assert modulo4.resultado_cruce_score(reporte) == 75.0


# ---------------------------------------------------------------------
# calcular_score_extraccion — penalización por ajustes manuales
# ---------------------------------------------------------------------

def test_penalizacion_por_campos_ajustados():
    rut = _rut_juridica_completo()
    cc = {"estado": "OK"}
    reporte_cruce = {"comparaciones": [{"score": 100.0}]}
    sin_ajustes = modulo4.calcular_score_extraccion(rut, cc, None, reporte_cruce, "tarjeta_credito", 0)
    con_dos_ajustes = modulo4.calcular_score_extraccion(rut, cc, None, reporte_cruce, "tarjeta_credito", 2)
    assert con_dos_ajustes["score"] == round(sin_ajustes["score"] - 10, 1)


def test_score_nunca_negativo():
    rut = _rut_juridica_completo()
    resultado = modulo4.calcular_score_extraccion(rut, None, None, None, "tarjeta_credito", 100)
    assert resultado["score"] == 0.0


# ---------------------------------------------------------------------
# evaluar_compliance_simulado / decidir_enrutamiento / evaluar_modulo4
# ---------------------------------------------------------------------

def test_compliance_sin_coincidencia():
    resultado = modulo4.evaluar_compliance_simulado("000000000", ["EMPRESA SINTETICA ALFA S.A.S."])
    assert resultado["coincidencia"] is False


def test_compliance_coincidencia_por_nit():
    resultado = modulo4.evaluar_compliance_simulado("900000000", [])
    assert resultado["coincidencia"] is True


def test_enrutamiento_compliance_gana_aunque_score_sea_perfecto():
    decision = modulo4.decidir_enrutamiento(100.0, {"coincidencia": True})
    assert decision["decision"] == "revision_humana"


def test_enrutamiento_aprobacion_automatica():
    decision = modulo4.decidir_enrutamiento(95.0, {"coincidencia": False})
    assert decision["decision"] == "aprobacion_automatica"


def test_enrutamiento_score_bajo_umbral():
    decision = modulo4.decidir_enrutamiento(94.9, {"coincidencia": False})
    assert decision["decision"] == "revision_humana"


def test_evaluar_modulo4_completo_aprueba_automaticamente():
    rut = _rut_juridica_completo()
    cc = {"estado": "OK", "campos": {"razon_social": _campo("EMPRESA SINTETICA ALFA SAS")}}
    reporte_cruce = {"comparaciones": [{"score": 100.0}], "representantes_consolidados": []}
    resultado = modulo4.evaluar_modulo4(rut, cc, None, reporte_cruce, medio_pago="tarjeta_credito")
    assert resultado["enrutamiento"]["decision"] == "aprobacion_automatica"


def test_evaluar_modulo4_verifica_representantes_consolidados_no_solo_razon_social():
    rut = _rut_juridica_completo()
    reporte_cruce = {
        "comparaciones": [],
        "representantes_consolidados": [{"nombre": "PERSONA DE PRUEBA COMPLIANCE"}],
    }
    resultado = modulo4.evaluar_modulo4(rut, None, None, reporte_cruce, medio_pago="tarjeta_credito")
    assert resultado["compliance"]["coincidencia"] is True
    assert resultado["enrutamiento"]["decision"] == "revision_humana"
