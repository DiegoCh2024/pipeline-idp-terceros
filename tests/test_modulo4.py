# -*- coding: utf-8 -*-
"""
Pruebas del Módulo 4 (score de confiabilidad y enrutamiento). Usa
diccionarios sintéticos, igual que los demás tests de este proyecto.
"""
from idp_terceros import modulo3, modulo4


def _campo(valor, categoria="A", confianza=0.95):
    return {"valor": valor, "categoria": categoria, "confianza": confianza}


def _rut_juridica_completo():
    return {
        "tipo_persona": "juridica", "num_hojas": 4,
        "estado_actual": [], "representantes": [], "socios": [],
        "campos": {
            "nit": _campo("900150015"),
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
    rut_juridica = {"tipo_persona": "juridica", "num_hojas": 4, "estado_actual": [], "representantes": [], "socios": []}
    completitud = modulo4.completitud_documental(rut_juridica, resultado_cc=None, medio_pago="tarjeta_credito")
    assert completitud <= 0.5


def test_completitud_juridica_completa_con_cc_es_1():
    rut_juridica = {"tipo_persona": "juridica", "num_hojas": 4, "estado_actual": [], "representantes": [], "socios": []}
    cc_ok = {"estado": "OK"}
    completitud = modulo4.completitud_documental(rut_juridica, resultado_cc=cc_ok, medio_pago="tarjeta_credito")
    assert completitud == 1.0


def test_completitud_certificacion_bancaria_solo_cuenta_con_transferencia():
    rut_juridica = {"tipo_persona": "juridica", "num_hojas": 4, "estado_actual": [], "representantes": [], "socios": []}
    cc_ok = {"estado": "OK"}
    con_tarjeta = modulo4.completitud_documental(rut_juridica, cc_ok, resultado_cb=None, medio_pago="tarjeta_credito")
    con_transferencia_sin_cb = modulo4.completitud_documental(rut_juridica, cc_ok, resultado_cb=None, medio_pago="transferencia")
    assert con_tarjeta == 1.0
    assert con_transferencia_sin_cb < 1.0


def test_completitud_rut_de_3_hojas_sin_socios_no_se_penaliza():
    """
    Caso real confirmado (NIT 9001500086, ficha sección 7.2): un RUT de persona jurídica sin
    socios/accionistas que declarar simplemente no trae la hoja 4 -- el documento real tiene 3
    páginas, no 4 (confirmado contra el pie de página "Página 2 de 3"). Antes esto hacía bajar
    la completitud a 91.7% aunque el documento estuviera perfectamente completo para lo que
    realmente contiene. Con num_hojas=3, la hoja 4 ya no cuenta como "faltante".
    """
    rut_tres_hojas = {"tipo_persona": "juridica", "num_hojas": 3, "estado_actual": [], "representantes": []}
    cc_ok = {"estado": "OK"}
    completitud = modulo4.completitud_documental(rut_tres_hojas, resultado_cc=cc_ok, medio_pago="tarjeta_credito")
    assert completitud == 1.0


def test_completitud_hoja_que_el_documento_si_tiene_pero_no_se_parseo_si_penaliza():
    """Lo contrario del caso anterior: si num_hojas indica que la hoja 4 SÍ existe en el PDF
    pero no se encontró la clave "socios" (fallo real de parseo, no ausencia legítima), sí
    debe penalizar -- la distinción es por qué falta el dato, no si falta."""
    rut_con_hoja4_sin_parsear = {"tipo_persona": "juridica", "num_hojas": 4, "estado_actual": [], "representantes": []}
    cc_ok = {"estado": "OK"}
    completitud = modulo4.completitud_documental(rut_con_hoja4_sin_parsear, resultado_cc=cc_ok, medio_pago="tarjeta_credito")
    assert completitud < 1.0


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
    resultado = modulo4.evaluar_compliance_simulado("900150015", ["EMPRESA SINTETICA ALFA S.A.S."])
    assert resultado["coincidencia"] is False


def test_compliance_coincidencia_por_nit():
    resultado = modulo4.evaluar_compliance_simulado("900000000", [])
    assert resultado["coincidencia"] is True


def test_enrutamiento_compliance_gana_aunque_score_sea_perfecto():
    decision = modulo4.decidir_enrutamiento(100.0, {"coincidencia": True})
    assert decision["decision"] == "revision_humana"


def test_el_umbral_de_aprobacion_automatica_es_92():
    """Decisión del autor (11 de octubre de 2026), antes 95 %: ver docs/umbral-aprobacion-automatica.md."""
    assert modulo4.UMBRAL_APROBACION_AUTOMATICA == 92


def test_enrutamiento_aprobacion_automatica_en_el_umbral_y_por_encima():
    for score in (92.0, 94.8, 100.0):
        decision = modulo4.decidir_enrutamiento(score, {"coincidencia": False})
        assert decision["decision"] == "aprobacion_automatica", score


def test_enrutamiento_score_bajo_umbral():
    for score in (91.9, 90.0, 84.6):
        decision = modulo4.decidir_enrutamiento(score, {"coincidencia": False})
        assert decision["decision"] == "revision_humana", score
        assert "92%" in decision["motivo"]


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


def test_caso_de_referencia_el_umbral_es_alcanzable():
    """
    Ningún trámite real de la muestra disponible (ver ficha, sección 7.1) alcanzó nunca la
    aprobación automática -- las 5 Cámaras de Comercio reales están vencidas o sin OCR calibrado,
    lo que le resta la mitad de la completitud documental sin importar qué tan bien se haya
    extraído el resto. Este caso fija, como regresión, que el umbral del 95% SÍ es alcanzable por
    construcción con un trámite completo y sin discrepancias -- para que un cambio futuro en la
    fórmula no lo rompa sin que nadie se dé cuenta. Datos sintéticos, ninguna empresa real.
    """
    rut = {
        "tipo_persona": "juridica", "num_hojas": 4, "estado_actual": [], "socios": [],
        "representantes": [{"nombre_completo": "REPRESENTANTE SINTETICO UNO", "numero_identificacion": "10000003"}],
        "campos": {
            "nit": _campo("901234567"),
            "razon_social": _campo("EMPRESA SINTETICA ZETA S.A.S."),
            "actividad_principal_codigo": _campo("5229", categoria="B", confianza=0.9),
            "direccion_principal": _campo("CALLE 93 N 11 30"),
            "ciudad": _campo("Bogotá, D.C."),
            "correo_electronico": _campo("contacto@solucionesandinas.ejemplo.test"),
            "telefono_1": _campo("6017431234"),
        },
    }
    cc = {
        "estado": "OK",
        "campos": {
            "razon_social": _campo("EMPRESA SINTETICA ZETA SAS"),
            "ciiu_principal": _campo("5229", categoria="B", confianza=0.9),
            "tamano_empresa": _campo("PEQUEÑA EMPRESA", categoria="B", confianza=0.9),
        },
        "representantes": [{"nombre": "Representante Sintetico Uno", "numero_identificacion": "10000003", "cargo": "Representante Legal"}],
    }
    cb = {"estado": "OK", "campos": {"nombre_titular": _campo("EMPRESA SINTETICA ZETA SAS", confianza=0.9)}}

    reporte_cruce = modulo3.cruzar_documentos(rut, cc, cb)
    resultado = modulo4.evaluar_modulo4(rut, cc, cb, reporte_cruce, medio_pago="tarjeta_credito")

    assert resultado["score_extraccion"]["score"] >= 95
    assert resultado["enrutamiento"]["decision"] == "aprobacion_automatica"
