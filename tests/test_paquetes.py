# -*- coding: utf-8 -*-
"""
Paquetes de salida (listas restrictivas y ERP). Todo es sintético: ningún documento ni dato de un tercero real.

Principio que se prueba: ninguna omisión silenciosa. Cada caso de omisión o de error de identificación debe
terminar como alerta o como paquete no listo, nunca como un paquete que parece completo.
"""
import copy

import jsonschema
import pytest

from idp_terceros import modulo1, paquetes
from idp_terceros.modulo1 import FLUJO_VINCULACION, TRAMITES
from idp_terceros.paquetes import (
    ESTADO_LISTO, ESTADO_LISTO_CON_ALERTAS, ESTADO_NO_LISTO, ESQUEMAS_PAQUETES, construir_paquete_erp,
    construir_paquete_listas, construir_paquetes, validar_paquete,
)
from idp_terceros.rut import calcular_dv_nit

NIT = "900150015"        # sintético; DV 8
NIT_SOCIO = "800150003"  # sintético; DV 7


def _campo(valor, confianza=0.95):
    return {"valor": valor, "categoria": "A", "confianza": confianza}


def _rep_rut(numero="10000001", nombre="REPRESENTANTE SINTETICO UNO", confianza=0.85, tipo="13"):
    return {"tipo_documento_codigo": tipo, "numero_identificacion": numero, "nombre_completo": nombre,
            "tipo_representacion_texto": "Representante legal principal", "confianza": confianza, "hoja": 3}


def _rep_cc(numero="10000001", nombre="Representante Sintetico Uno", cargo="Representante Legal", confianza=0.85):
    return {"cargo": cargo, "nombre": nombre, "tipo_documento": "CC", "numero_identificacion": numero,
            "confianza": confianza}


def _socio(raw=NIT_SOCIO + "7", nombre="EMPRESA SINTETICA BETA S.A.S.", porcentaje="100.00", codigo="31"):
    return {"tipo_documento_codigo": codigo, "identificacion_raw": raw, "razon_social_o_nombre": nombre,
            "porcentaje_participacion": porcentaje, "nacionalidad": "COLOMBIA", "confianza": 0.8, "hoja": 4}


def _rut(tipo="juridica", num_hojas=4, representantes=None, socios=None, codigos=("05", "07", "42", "48"),
         nit=NIT, dv="8", ciudad="Bogotá, D.C.", ciiu="6411", **extra):
    nombre = {"razon_social": _campo("EMPRESA SINTETICA ALFA S.A.S.")} if tipo == "juridica" else \
        {"nombre_completo": _campo("PERSONA SINTETICA DE PRUEBA")}
    campos = {"nit": _campo(nit), "dv": _campo(dv), "direccion_principal": _campo("CALLE FALSA 123"),
              "ciudad": _campo(ciudad), "correo_electronico": _campo("contacto@ejemplo.test"),
              "telefono_1": _campo("3000000000"), "actividad_principal_codigo": _campo(ciiu), **nombre}
    campos.update(extra)
    rut = {"estado": "OK", "tipo_persona": tipo, "num_hojas": num_hojas, "campos": campos,
           "responsabilidades": [{"codigo": c} for c in codigos], "banderas_tributarias": {}}
    if representantes is not None:
        rut["representantes"] = representantes
    if socios is not None:
        rut["socios"] = socios
    return rut


def _cc(representantes=None):
    return {"estado": "OK", "campos": {"nit": _campo(NIT), "razon_social": _campo("EMPRESA SINTETICA ALFA S.A.S."),
                                       "tamano_empresa": _campo("PEQUEÑA EMPRESA")},
            "representantes": representantes if representantes is not None else []}


def _tramite(rut, cc=None, cb=None, medio_pago=None):
    tipo = rut.get("tipo_persona", "juridica")
    modulo1.generar_invitacion(NIT, tipo, "Tercero sintético", "proveedor", "contacto@ejemplo.test")
    t = TRAMITES[list(TRAMITES)[-1]]
    t["rut_resultado"], t["cc_resultado"], t["cert_bancaria_resultado"], t["medio_pago"] = rut, cc, cb, medio_pago
    return t


def _codigos(paquete, severidad=None):
    return {a["codigo"] for a in paquete["alertas"] if severidad is None or a["severidad"] == severidad}


def _juridica_completa():
    return _tramite(_rut(representantes=[_rep_rut()], socios=[_socio()]), _cc([_rep_cc()]))


# ---------------------------------------------------------------------
# Los datos de prueba son coherentes
# ---------------------------------------------------------------------

def test_los_digitos_de_verificacion_sinteticos_son_correctos():
    assert calcular_dv_nit(NIT) == 8 and calcular_dv_nit(NIT_SOCIO) == 7


# ---------------------------------------------------------------------
# Paquete para listas: caso completo
# ---------------------------------------------------------------------

def test_persona_juridica_completa_sale_lista_y_valida_su_esquema():
    p = construir_paquete_listas(_juridica_completa())
    assert p["estado"] == ESTADO_LISTO and p["alertas"] == [] and validar_paquete(p) == []
    assert p["tercero"]["nit"] == NIT and p["resultado_consulta_listas"] is None
    assert len(p["personas_relacionadas"]) == 2
    rep, socio = p["personas_relacionadas"]
    assert rep["estado_revision"] == "VERIFICADA_ENTRE_FUENTES"
    assert sorted(rep["fuentes"]) == ["camara_comercio", "rut"]
    assert rep["tipo_documento_codigo"] == "13" and rep["relaciones"] == ["representante_legal"]
    assert socio["numero_identificacion"] == NIT_SOCIO and socio["dv"] == "7" and socio["participacion_porcentaje"] == 100.0
    assert socio["relaciones"] == ["socio_o_miembro_de_junta_directiva"]


def test_la_cobertura_declara_lo_que_el_prototipo_no_extrae():
    c = construir_paquete_listas(_juridica_completa())["cobertura"]
    assert c["fuentes_leidas"] == ["rut", "camara_comercio"] and c["fuentes_faltantes"] == []
    assert c["personas_halladas"] == 2 and c["personas_a_revisar"] == 0 and c["completitud_personas"] == 1.0
    assert any("beneficiarios_finales" in x for x in c["no_extraido_por_el_prototipo"])
    assert c["rut"] == {"hojas_en_el_documento": 4, "hoja_representantes_leida": True, "hoja_socios_leida": True}


def test_persona_natural_no_tiene_personas_relacionadas_y_sale_lista():
    t = _tramite(_rut(tipo="natural", num_hojas=1))
    p = construir_paquete_listas(t)
    assert p["estado"] == ESTADO_LISTO and p["personas_relacionadas"] == []
    assert p["cobertura"]["completitud_personas"] is None and p["cobertura"]["rut"] is None


# ---------------------------------------------------------------------
# Ninguna omisión silenciosa
# ---------------------------------------------------------------------

def test_juridica_sin_ningun_representante_no_sale_lista():
    t = _tramite(_rut(representantes=[], socios=[]), _cc([]))
    p = construir_paquete_listas(t)
    assert p["estado"] == ESTADO_NO_LISTO and "SIN_REPRESENTANTES" in _codigos(p, "BLOQUEO")


def test_rut_parcial_con_solo_la_primera_pagina_avisa_que_no_puede_verificar_personas():
    t = _tramite(_rut(num_hojas=1), _cc([_rep_cc()]))
    p = construir_paquete_listas(t)
    assert p["estado"] == ESTADO_LISTO_CON_ALERTAS
    assert {"RUT_SIN_HOJA_REPRESENTANTES", "RUT_SIN_HOJA_SOCIOS"} <= _codigos(p)
    assert p["cobertura"]["rut"]["hoja_representantes_leida"] is False
    assert [x["nombre"] for x in p["personas_relacionadas"]] == ["Representante Sintetico Uno"]


def test_rut_de_tres_hojas_sin_socios_es_legitimo_y_no_alerta():
    # Una persona jurídica sin socios que declarar trae 3 hojas, no 4: no es una omisión.
    t = _tramite(_rut(num_hojas=3, representantes=[_rep_rut()], socios=[]), _cc([_rep_cc()]))
    assert construir_paquete_listas(t)["estado"] == ESTADO_LISTO


def test_representante_que_solo_esta_en_una_fuente_se_revisa():
    t = _tramite(_rut(representantes=[_rep_rut(), _rep_rut("10000002", "REPRESENTANTE SINTETICO DOS")], socios=[]),
                 _cc([_rep_cc()]))
    p = construir_paquete_listas(t)
    assert p["estado"] == ESTADO_LISTO_CON_ALERTAS and "PERSONA_EN_UNA_SOLA_FUENTE" in _codigos(p)
    dos = next(x for x in p["personas_relacionadas"] if x["numero_identificacion"] == "10000002")
    assert dos["estado_revision"] == "REQUIERE_REVISION"
    assert p["cobertura"]["personas_a_revisar"] == 1 and p["cobertura"]["completitud_personas"] == 0.5


def test_persona_sin_numero_de_identificacion_bloquea_el_paquete():
    t = _tramite(_rut(representantes=[_rep_rut(numero="")], socios=[]), _cc([]))
    p = construir_paquete_listas(t)
    assert p["estado"] == ESTADO_NO_LISTO and "PERSONA_SIN_IDENTIFICACION" in _codigos(p, "BLOQUEO")


def test_persona_sin_nombre_bloquea_el_paquete():
    t = _tramite(_rut(representantes=[_rep_rut(nombre="")], socios=[]), _cc([]))
    assert "PERSONA_SIN_NOMBRE" in _codigos(construir_paquete_listas(t), "BLOQUEO")


def test_socio_con_nit_cuyo_digito_no_cuadra_no_se_da_por_identificado():
    # 8001500038: el último dígito debería ser 7; podría ser un error de lectura.
    t = _tramite(_rut(representantes=[_rep_rut()], socios=[_socio(raw="8001500038")]), _cc([_rep_cc()]))
    p = construir_paquete_listas(t)
    assert p["estado"] == ESTADO_NO_LISTO and "IDENTIFICACION_NO_VERIFICABLE" in _codigos(p, "BLOQUEO")
    socio = p["personas_relacionadas"][-1]
    assert socio["numero_identificacion"] is None and socio["identificacion_cruda"] == "8001500038"
    assert socio["estado_revision"] == "REQUIERE_REVISION"


def test_socio_con_cedula_no_necesita_digito_de_verificacion():
    t = _tramite(_rut(representantes=[_rep_rut()], socios=[_socio(raw="10000009", codigo="13", nombre="SOCIO SINTETICO")]),
                 _cc([_rep_cc()]))
    p = construir_paquete_listas(t)
    assert p["estado"] == ESTADO_LISTO and p["personas_relacionadas"][-1]["numero_identificacion"] == "10000009"


def test_mismo_nombre_con_numeros_distintos_entre_fuentes_es_un_conflicto():
    t = _tramite(_rut(representantes=[_rep_rut(numero="10000001")], socios=[]), _cc([_rep_cc(numero="10000099")]))
    p = construir_paquete_listas(t)
    assert p["estado"] == ESTADO_NO_LISTO and "CONFLICTO_IDENTIFICACION" in _codigos(p, "BLOQUEO")
    assert len(p["personas_relacionadas"]) == 1  # no se pierde a la persona ni se duplica


def test_lectura_de_baja_confianza_se_marca_para_revision():
    t = _tramite(_rut(representantes=[_rep_rut(confianza=0.5)], socios=[]), _cc([_rep_cc(confianza=0.5)]))
    p = construir_paquete_listas(t)
    assert "CONFIANZA_BAJA" in _codigos(p) and p["personas_relacionadas"][0]["estado_revision"] == "REQUIERE_REVISION"


def test_tabla_de_representantes_ilegible_en_la_camara_no_pasa_desapercibida():
    ilegible = {"_advertencia": "No se pudo parsear la tabla", "bloque_crudo": "...", "confianza": 0.0}
    t = _tramite(_rut(representantes=[_rep_rut()], socios=[]), _cc([ilegible]))
    p = construir_paquete_listas(t)
    assert "TABLA_REPRESENTANTES_NO_LEIDA" in _codigos(p)
    assert [x["numero_identificacion"] for x in p["personas_relacionadas"]] == ["10000001"]  # no se inventa una persona vacía


def test_tipo_de_documento_invalido_para_representante_se_bloquea():
    # Los códigos 11 y 12 (registro civil, tarjeta de identidad) no se usan para quien ejerce representación legal.
    t = _tramite(_rut(representantes=[_rep_rut(tipo="12")], socios=[]), _cc([]))
    assert "TIPO_DOCUMENTO_NO_VALIDO" in _codigos(construir_paquete_listas(t), "BLOQUEO")


def test_participaciones_que_superan_el_100_por_ciento_alertan():
    t = _tramite(_rut(representantes=[_rep_rut()], socios=[
        _socio(porcentaje="70.00"), _socio(raw="10000009", codigo="13", nombre="SOCIO SINTETICO", porcentaje="60.00")]),
        _cc([_rep_cc()]))
    assert "PARTICIPACION_SUPERA_100" in _codigos(construir_paquete_listas(t))


def test_la_misma_persona_como_representante_y_socio_es_una_sola():
    t = _tramite(_rut(representantes=[_rep_rut()], socios=[_socio(raw="10000001", codigo="13", nombre="REPRESENTANTE SINTETICO UNO", porcentaje="100.00")]),
                 _cc([_rep_cc()]))
    p = construir_paquete_listas(t)
    assert len(p["personas_relacionadas"]) == 1
    assert p["personas_relacionadas"][0]["relaciones"] == ["representante_legal", "socio_o_miembro_de_junta_directiva"]


def test_el_suplente_se_distingue_del_principal():
    t = _tramite(_rut(representantes=[_rep_rut()], socios=[]),
                 _cc([_rep_cc(), _rep_cc("10000002", "Suplente Sintetico", "Suplente Del Gerente")]))
    relaciones = {x["numero_identificacion"]: x["relaciones"] for x in construir_paquete_listas(t)["personas_relacionadas"]}
    assert relaciones["10000002"] == ["representante_legal_suplente"]


def test_sin_rut_el_paquete_no_sale_lista():
    t = _tramite({}, None)
    t["rut_resultado"] = None
    p = construir_paquete_listas(t)
    assert p["estado"] == ESTADO_NO_LISTO and "TERCERO_SIN_NIT" in _codigos(p) and "rut" in p["cobertura"]["fuentes_faltantes"]


def test_nit_con_digito_de_verificacion_incorrecto_bloquea():
    t = _tramite(_rut(representantes=[_rep_rut()], socios=[], dv="3"), _cc([_rep_cc()]))
    assert "NIT_DV_NO_COINCIDE" in _codigos(construir_paquete_listas(t), "BLOQUEO")


# ---------------------------------------------------------------------
# Configuración, contrato y versionado
# ---------------------------------------------------------------------

def test_la_severidad_de_cada_alerta_es_configurable(monkeypatch):
    monkeypatch.setitem(paquetes.SEVERIDAD_ALERTAS_PAQUETE, "PERSONA_EN_UNA_SOLA_FUENTE", paquetes.SEV_PAQ_BLOQUEO)
    t = _tramite(_rut(representantes=[_rep_rut(), _rep_rut("10000002", "REPRESENTANTE SINTETICO DOS")], socios=[]),
                 _cc([_rep_cc()]))
    assert construir_paquete_listas(t)["estado"] == ESTADO_NO_LISTO


def test_todas_las_alertas_tienen_severidad_configurada():
    # Cada código que el módulo puede emitir debe estar en la tabla: un KeyError aquí sería una omisión del propio código.
    import re
    fuente = open(paquetes.__file__, encoding="utf-8").read()
    usados = set(re.findall(r'_alerta\(\s*"([A-Z_]+)"', fuente))
    assert usados and usados <= set(paquetes.SEVERIDAD_ALERTAS_PAQUETE), usados - set(paquetes.SEVERIDAD_ALERTAS_PAQUETE)


@pytest.mark.parametrize("tipo", sorted(ESQUEMAS_PAQUETES))
def test_los_esquemas_son_json_schema_validos(tipo):
    jsonschema.Draft202012Validator.check_schema(ESQUEMAS_PAQUETES[tipo])


def test_un_paquete_listo_con_una_persona_sin_identificacion_incumple_el_esquema():
    p = construir_paquete_listas(_juridica_completa())
    manipulado = copy.deepcopy(p)
    manipulado["personas_relacionadas"][0]["numero_identificacion"] = None
    assert validar_paquete(manipulado), "el esquema debe rechazar un paquete listo con una persona sin número"
    manipulado["estado"] = ESTADO_NO_LISTO  # como paquete no listo, en cambio, es válido: describe el problema
    assert validar_paquete(manipulado) == []


def test_un_paquete_que_incumple_su_esquema_nunca_sale_como_listo(monkeypatch):
    t = _juridica_completa()
    t["rut_resultado"]["campos"]["nit"]["valor"] = "12"  # NIT demasiado corto para el esquema
    t["rut_resultado"]["campos"]["dv"]["valor"] = "4"
    p = construir_paquete_listas(t)
    assert p["estado"] == ESTADO_NO_LISTO and p["errores_esquema"]


def test_cada_construccion_es_una_version_nueva_y_la_huella_sigue_al_contenido():
    t = _juridica_completa()
    primero = construir_paquetes(t)
    segundo = construir_paquetes(t)
    assert primero["listas"]["version_paquete"] == 1 and segundo["listas"]["version_paquete"] == 2
    assert primero["erp"]["version_paquete"] == 1 and segundo["erp"]["version_paquete"] == 2
    # contenido igual (salvo la versión) → huella distinta solo por la versión; mismo contenido y versión → igual huella
    de_nuevo = construir_paquete_listas(t, version=1)
    assert de_nuevo["huella_sha256"] == primero["listas"]["huella_sha256"]
    t["rut_resultado"]["representantes"][0]["nombre_completo"] = "OTRO NOMBRE SINTETICO"
    cambiado = construir_paquete_listas(t, version=1)
    assert cambiado["huella_sha256"] != primero["listas"]["huella_sha256"]


# ---------------------------------------------------------------------
# Paquete para el ERP
# ---------------------------------------------------------------------

def _cb(cuenta="12345678901", confianza=0.95):
    return {"estado": "OK", "campos": {"banco": _campo("BANCO SINTETICO"), "tipo_cuenta": _campo("AHORROS"),
                                       "numero_cuenta": _campo(cuenta, confianza),
                                       "nombre_titular": _campo("EMPRESA SINTETICA ALFA S.A.S.")}}


def test_paquete_erp_completo_sale_listo_con_el_origen_de_cada_campo():
    t = _tramite(_rut(representantes=[_rep_rut()], socios=[]), _cc([_rep_cc()]), _cb(), "transferencia")
    p = construir_paquete_erp(t)
    assert p["estado"] == ESTADO_LISTO and validar_paquete(p) == []
    assert p["tercero"]["tamano_empresa"] == "PEQUEÑA EMPRESA"
    assert p["tributario"]["responsabilidades"] == ["05", "07", "42", "48"]
    assert p["pago"]["certificacion_bancaria"]["numero_cuenta"] == "12345678901"
    assert p["origen_de_campos"]["nit"] == {"origen": "extraido", "documento": "rut", "confianza": 0.95}
    assert p["origen_de_campos"]["medio_pago"]["origen"] == "manual"
    assert p["origen_de_campos"]["numero_cuenta"]["documento"] == "certificacion_bancaria"
    assert p["tributario"]["ica"]["origen"] == "interpretado"  # CIIU 6411 en Bogotá: 14 por mil


def test_paquete_erp_sin_medio_de_pago_ni_campos_del_rut_alerta_y_lista_lo_ausente():
    rut = _rut(representantes=[_rep_rut()], socios=[])
    del rut["campos"]["correo_electronico"]
    p = construir_paquete_erp(_tramite(rut, _cc([_rep_cc()])))
    assert p["estado"] == ESTADO_LISTO_CON_ALERTAS and "CAMPO_AUSENTE" in _codigos(p)
    assert {"correo_electronico", "medio_pago"} <= set(p["cobertura"]["campos_ausentes"])
    assert p["origen_de_campos"]["correo_electronico"]["origen"] == "ausente"


def test_transferencia_sin_cuenta_bloquea_el_paquete_erp():
    p = construir_paquete_erp(_tramite(_rut(representantes=[_rep_rut()], socios=[]), _cc([_rep_cc()]), None, "transferencia"))
    assert p["estado"] == ESTADO_NO_LISTO and "TRANSFERENCIA_SIN_CUENTA" in _codigos(p, "BLOQUEO")


def test_cuenta_leida_con_baja_confianza_se_marca():
    t = _tramite(_rut(representantes=[_rep_rut()], socios=[]), _cc([_rep_cc()]), _cb(confianza=0.5), "transferencia")
    assert "CAMPO_CRITICO_CONFIANZA_BAJA" in _codigos(construir_paquete_erp(t))


def test_la_matriz_tributaria_se_refleja_en_el_paquete_erp():
    # RT-01: 05 y 47 juntos es un bloqueo; RT-09: persona jurídica sin 42 es una alerta.
    bloqueo = construir_paquete_erp(_tramite(_rut(codigos=("05", "47", "07", "42"), representantes=[_rep_rut()], socios=[]), _cc([_rep_cc()]), _cb(), "transferencia"))
    assert bloqueo["estado"] == ESTADO_NO_LISTO and "REGLA_TRIBUTARIA_BLOQUEO" in _codigos(bloqueo)
    assert [h["id"] for h in bloqueo["tributario"]["hallazgos_matriz"]] == ["RT-01"]
    alerta = construir_paquete_erp(_tramite(_rut(codigos=("05", "07", "48"), representantes=[_rep_rut()], socios=[]), _cc([_rep_cc()]), _cb(), "transferencia"))
    assert alerta["estado"] == ESTADO_LISTO_CON_ALERTAS and "REGLA_TRIBUTARIA_ALERTA" in _codigos(alerta)


def test_ica_de_otra_ciudad_queda_manual_en_el_paquete():
    t = _tramite(_rut(ciudad="Medellín", representantes=[_rep_rut()], socios=[]), _cc([_rep_cc()]), _cb(), "transferencia")
    ica = construir_paquete_erp(t)["tributario"]["ica"]
    assert ica["aplica"] is False and ica["origen"] == "manual"


def test_construir_paquetes_entrega_los_dos_paquetes():
    p = construir_paquetes(_juridica_completa())
    assert set(p) == {"listas", "erp"} and p["listas"]["tipo_paquete"] == "listas_restrictivas" and p["erp"]["tipo_paquete"] == "erp"


# ---------------------------------------------------------------------
# Conexión con el cierre del trámite
# ---------------------------------------------------------------------

def test_el_cierre_completo_entrega_los_paquetes_y_un_caso_incompleto_no_sale_listo():
    from idp_terceros import modulo7
    codigo = "TRM-PAQ-001"
    TRAMITES[codigo] = {
        "codigo": codigo,
        "rut_resultado": {
            "tipo_persona": "juridica", "estado": "OK", "estado_actual": [], "representantes": [], "socios": [],
            "campos": {"nit": _campo(NIT), "dv": _campo("8"), "razon_social": _campo("X SAS")},
        },
        "cc_resultado": None, "cert_bancaria_resultado": None, "medio_pago": "tarjeta_credito",
    }
    resultado = modulo7.procesar_cierre_completo(codigo, "Ana Analista", "Analista", True)
    assert set(resultado["paquetes"]) == {"listas", "erp"}
    assert resultado["paquetes"]["listas"]["estado"] == ESTADO_NO_LISTO  # sin representantes: no se entrega como completo
    assert TRAMITES[codigo]["version_paquetes"] == 1


def test_los_esquemas_exportados_en_docs_coinciden_con_los_del_codigo():
    # Quien consume un paquete lee docs/esquemas/: si el código cambia sin regenerarlos, esta prueba lo avisa.
    import importlib.util
    import os
    raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    spec = importlib.util.spec_from_file_location("exportar", os.path.join(raiz, "scripts", "exportar_esquemas_paquetes.py"))
    exportar = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(exportar)
    for tipo in ESQUEMAS_PAQUETES:
        ruta = os.path.join(raiz, "docs", "esquemas", exportar.nombre_archivo(tipo))
        with open(ruta, encoding="utf-8", newline="") as f:
            assert f.read().replace("\r\n", "\n") == exportar.contenido(tipo), f"regenerar con scripts/exportar_esquemas_paquetes.py ({tipo})"


# ---------------------------------------------------------------------
# Brechas halladas con los casos sembrados (scripts/casos_sembrados.py) y cerradas después
# ---------------------------------------------------------------------
def test_unico_representante_omitido_por_el_rut_no_es_silencioso():
    t = _tramite(_rut(representantes=[], socios=[]), _cc([_rep_cc()]))
    p = construir_paquete_listas(t)
    assert "PERSONA_EN_UNA_SOLA_FUENTE" in _codigos(p) and p["estado"] != ESTADO_LISTO


def test_unico_representante_omitido_por_la_camara_no_es_silencioso():
    t = _tramite(_rut(representantes=[_rep_rut()], socios=[]), _cc([]))
    p = construir_paquete_listas(t)
    assert "PERSONA_EN_UNA_SOLA_FUENTE" in _codigos(p) and p["estado"] != ESTADO_LISTO


def test_camara_ilegible_no_duplica_la_alerta_por_persona():
    t = _tramite(_rut(representantes=[_rep_rut()], socios=[]),
                 _cc([{"_advertencia": "No se pudo parsear", "bloque_crudo": "...", "confianza": 0.0}]))
    c = _codigos(construir_paquete_listas(t))
    assert "TABLA_REPRESENTANTES_NO_LEIDA" in c and "PERSONA_EN_UNA_SOLA_FUENTE" not in c


def test_mismo_numero_con_nombre_distinto_entre_fuentes_se_alerta():
    t = _tramite(_rut(representantes=[_rep_rut(nombre="REPRESENTANTE SINTETICO UNO")], socios=[]),
                 _cc([_rep_cc(nombre="Persona Totalmente Distinta")]))
    p = construir_paquete_listas(t)
    assert "NOMBRE_DISTINTO_ENTRE_FUENTES" in _codigos(p)
    assert p["personas_relacionadas"][0]["estado_revision"] == "REQUIERE_REVISION"


def test_mismo_nombre_con_otro_orden_de_palabras_no_genera_falsa_alarma():
    t = _tramite(_rut(representantes=[_rep_rut(nombre="SINTETICO REPRESENTANTE UNO")], socios=[]),
                 _cc([_rep_cc(nombre="Representante Sintetico Uno")]))
    assert "NOMBRE_DISTINTO_ENTRE_FUENTES" not in _codigos(construir_paquete_listas(t))


def test_participaciones_que_no_suman_100_avisan_que_puede_faltar_un_socio():
    t = _tramite(_rut(representantes=[_rep_rut()], socios=[_socio(porcentaje="60.00")]), _cc([_rep_cc()]))
    p = construir_paquete_listas(t)
    assert "PARTICIPACION_INCOMPLETA" in _codigos(p) and p["estado"] == ESTADO_LISTO_CON_ALERTAS


def _cb_con_titular(nombre="EMPRESA SINTETICA ALFA S.A.S.", identificacion=None):
    cb = _cb()
    cb["campos"]["nombre_titular"] = _campo(nombre)
    if identificacion is not None:
        cb["campos"]["numero_identificacion_titular"] = _campo(identificacion)
    return cb


def test_titular_de_la_cuenta_con_otra_identificacion_bloquea_el_paquete_erp():
    t = _tramite(_rut(representantes=[_rep_rut()], socios=[]), _cc([_rep_cc()]), _cb_con_titular(identificacion="900100999"),
                 "transferencia")
    p = construir_paquete_erp(t)
    assert "TITULAR_CUENTA_IDENTIFICACION_DISTINTA" in _codigos(p) and p["estado"] == ESTADO_NO_LISTO


def test_titular_con_el_nit_del_tercero_con_o_sin_digito_de_verificacion_es_valido():
    for identificacion in (NIT, NIT + "8"):
        t = _tramite(_rut(representantes=[_rep_rut()], socios=[]), _cc([_rep_cc()]), _cb_con_titular(identificacion=identificacion),
                     "transferencia")
        assert not {c for c in _codigos(construir_paquete_erp(t)) if c.startswith("TITULAR")}


def test_titular_que_es_un_representante_legal_es_valido():
    t = _tramite(_rut(representantes=[_rep_rut()], socios=[]), _cc([_rep_cc()]),
                 _cb_con_titular(nombre="REPRESENTANTE SINTETICO UNO", identificacion="10000001"), "transferencia")
    assert not {c for c in _codigos(construir_paquete_erp(t)) if c.startswith("TITULAR")}


def test_titular_con_otro_nombre_alerta_pero_no_bloquea():
    t = _tramite(_rut(representantes=[_rep_rut()], socios=[]), _cc([_rep_cc()]),
                 _cb_con_titular(nombre="OTRA EMPRESA DISTINTA LTDA"), "transferencia")
    p = construir_paquete_erp(t)
    assert "TITULAR_CUENTA_NOMBRE_DISTINTO" in _codigos(p) and p["estado"] == ESTADO_LISTO_CON_ALERTAS


def test_titular_ilegible_no_pasa_en_silencio():
    cb = _cb()
    cb["campos"]["nombre_titular"] = _campo(None, 0.0)
    t = _tramite(_rut(representantes=[_rep_rut()], socios=[]), _cc([_rep_cc()]), cb, "transferencia")
    assert "TITULAR_CUENTA_NO_VERIFICABLE" in _codigos(construir_paquete_erp(t))
