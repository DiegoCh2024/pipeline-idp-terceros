# -*- coding: utf-8 -*-
"""T3 del plan de cierre de brechas: el número de cuenta no se toma como identificación del titular.

Riesgo que corrige: el patrón de identificación acepta «número» como tipo y lo normalizaba a NIT, de modo que un texto
como «Cuenta de ahorros número 0123456789», después del conector, podía tomarse como identificación del titular.
Además, un titular sin sufijo societario con «número» no puede declararse NIT. Todos los textos son sintéticos.
"""
from idp_terceros import certificacion_bancaria as cb


def test_cuenta_con_la_palabra_numero_despues_del_conector_no_es_identificacion():
    texto = ("Hacemos constar que nuestro cliente EMPRESA SINTETICA DELTA SAS tiene vigente una Cuenta de "
             "Ahorros número 0123456789 abierta el 2 de mayo de 2020.")
    nombre, tipo_doc, numero = cb._extraer_nombre_identificacion_cb(texto)
    assert numero is None
    assert tipo_doc is None


def test_producto_numero_no_es_identificacion():
    texto = "Hacemos constar que nuestro cliente EMPRESA SINTETICA DELTA SAS tiene el producto número 0123456789 activo."
    assert cb._extraer_nombre_identificacion_cb(texto)[2] is None


def test_numero_seguido_de_cuenta_no_es_identificacion():
    texto = "Hacemos constar que nuestro cliente EMPRESA SINTETICA DELTA SAS tiene el número 0123456789 de la cuenta corriente."
    assert cb._extraer_nombre_identificacion_cb(texto)[2] is None


def test_la_identificacion_real_se_toma_aunque_despues_venga_la_cuenta():
    texto = ("Hacemos constar que nuestro cliente EMPRESA SINTETICA DELTA SAS identificado con NIT 800.123.123 tiene "
             "una Cuenta de Ahorros número 0123456789.")
    nombre, tipo_doc, numero = cb._extraer_nombre_identificacion_cb(texto)
    assert (tipo_doc, numero) == ("NIT", "800123123")


def test_persona_natural_con_numero_a_secas_es_ambiguo_y_no_nit():
    texto = "Hacemos constar que nuestro cliente JUAN SINTETICO PEREZ identificado(a) con número 1012345678 tiene una cuenta."
    nombre, tipo_doc, numero = cb._extraer_nombre_identificacion_cb(texto)
    assert nombre == "JUAN SINTETICO PEREZ"
    assert numero == "1012345678"
    assert tipo_doc == "AMBIGUO"


def test_persona_juridica_con_numero_a_secas_sigue_siendo_nit_caso_bbva():
    texto = "Que EMPRESA SINTETICA GAMMA SAS identificado(a) con número 800.123.123 se encuentra vinculado(a)."
    assert cb._extraer_nombre_identificacion_cb("CERTIFICA\n\n" + texto)[1:] == ("NIT", "800123123")


def test_otros_sufijos_societarios_cuentan_como_persona_juridica():
    for razon in ("COMERCIALIZADORA EJEMPLO S.A.S.", "INVERSIONES EJEMPLO LTDA", "SERVICIOS EJEMPLO S.A.",
                  "FUNDACION EJEMPLO", "EJEMPLO Y CIA S. EN C."):
        texto = f"Hacemos constar que nuestro cliente {razon} identificado con número 900123456 tiene una cuenta."
        assert cb._extraer_nombre_identificacion_cb(texto)[1] == "NIT", razon


def test_cedula_explicita_sigue_siendo_cc():
    texto = "Hacemos constar que nuestro cliente JUAN SINTETICO PEREZ identificado con C.C. 1012345678 tiene una cuenta."
    assert cb._extraer_nombre_identificacion_cb(texto)[1:] == ("CC", "1012345678")


def test_el_tipo_ambiguo_baja_la_confianza_del_campo():
    texto = ("Hacemos constar que nuestro cliente JUAN SINTETICO PEREZ identificado con número 1012345678 tiene "
             "la cuenta de ahorros No 00123456789 desde el 1 de enero de 2020.")
    r = cb.parsear_certificacion_bancaria(texto, "nativo")
    tipo = r["campos"]["tipo_identificacion_titular"]
    assert tipo["valor"] == "AMBIGUO"
    assert tipo["confianza"] < r["campos"]["numero_identificacion_titular"]["confianza"]
