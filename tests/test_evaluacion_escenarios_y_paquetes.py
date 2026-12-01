# -*- coding: utf-8 -*-
"""Revisión de la asesora del 27 de noviembre de 2026: tareas R12 (escenarios de alerta y de aprobación) y R13 (paquetes frente
al esquema, con sintéticos). Ver docs/plan-cierre-brechas.md."""
import importlib.util
import os
import sys

import yaml

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EVAL = os.path.join(RAIZ, "scripts", "evaluacion")


def _cargar(nombre):
    spec = importlib.util.spec_from_file_location(nombre, os.path.join(EVAL, nombre + ".py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


# ---------------------------------------------------------------- R12
def test_r12_regla_que_produce_la_decision():
    ea = _cargar("escenarios_alerta_aprobacion")
    def m4(decision, coincidencia=False, **enr):
        return {"compliance": {"coincidencia": coincidencia}, "enrutamiento": dict(decision=decision, **enr)}
    assert ea.regla(m4("revision_humana", coincidencia=True)) == "coincidencia en la lista simulada"
    assert ea.regla(m4("revision_humana", revision_humana_obligatoria=True)) == "revisión obligatoria"
    assert ea.regla(m4("revision_humana", motivos_paquetes=["paquete para el ERP: LISTO_CON_ALERTAS"])) == "condición de los paquetes"
    assert ea.regla(m4("revision_humana")) == "puntaje bajo el umbral"
    assert ea.regla(m4("aprobacion_automatica")) == "todas las condiciones"


def test_r12_alerta_de_confianza_en_los_paquetes():
    ea = _cargar("escenarios_alerta_aprobacion")
    def p(*codigos):
        return {"alertas": [{"codigo": c} for c in codigos]}
    assert ea.alerta_de_confianza({"listas": p(), "erp": p("CAMPO_CRITICO_CONFIANZA_BAJA")})
    assert ea.alerta_de_confianza({"listas": p("CONFIANZA_BAJA"), "erp": p()})
    assert not ea.alerta_de_confianza({"listas": p("PERSONA_EN_UNA_SOLA_FUENTE"), "erp": p("CAMPO_AUSENTE")})


def test_r12_nit_alterado_conserva_un_digito_de_verificacion_valido():
    ea = _cargar("escenarios_alerta_aprobacion")
    sys.path.insert(0, os.path.join(RAIZ, "src"))
    from idp_terceros.rut import calcular_dv_nit
    for k in range(0, 2000, 37):
        nit = str(10 ** 8 + k)
        nuevo, dv = ea.nit_con_dv_valido(nit)
        assert nuevo != nit and len(nuevo) == len(nit) and dv == str(calcular_dv_nit(nuevo))


def test_r12_los_pesos_del_puntaje_estan_en_el_inventario_y_coinciden_con_la_configuracion():
    with open(os.path.join(RAIZ, "docs", "inventario.yaml"), encoding="utf-8") as f:
        inv = yaml.safe_load(f)["puntaje_extraccion"]
    with open(os.path.join(RAIZ, "config", "parametros.yaml"), encoding="utf-8") as f:
        par = yaml.safe_load(f)
    s, a = par["score_modulo4"], par["aprobacion_automatica"]
    assert (inv["peso_confianza_ocr"], inv["peso_completitud"], inv["peso_cruce_modulo3"]) == (
        s["peso_confianza_ocr"], s["peso_completitud"], s["peso_cruce_modulo3"])
    assert inv["peso_categoria"] == s["peso_categoria"]
    assert inv["umbral_aprobacion_automatica"] == a["umbral"]
    assert inv["estados_paquete_permitidos"] == a["estados_paquete_permitidos"]
    assert inv["umbral_confianza_alerta"] == par["paquetes"]["umbral_confianza_persona"]


# ---------------------------------------------------------------- R13
VERDAD = {"tipo_persona": "juridica", "nit": "123456789", "nombre": "EMPRESA SINTETICA S.A.S.", "direccion": "CALLE 1",
          "ciudad": "Cali", "correo": "a@ejemplo.test", "telefono": "3000000000", "ciiu": "6411",
          "representantes": [{"numero": "11111111"}], "socios": [{"codigo": "13", "numero": "22222222", "dv": ""}],
          "banco": "BANCO SINTETICO", "tipo_cuenta": "AHORROS", "numero_cuenta": "12345", "titular": "EMPRESA SINTETICA S.A.S."}


def _paquetes(**cambios):
    tercero = {"nit": "123456789", "razon_social_o_nombre": "EMPRESA SINTETICA S.A.S.", "direccion": "CALLE 1", "ciudad": "Cali",
               "correo_electronico": "a@ejemplo.test", "telefono": "3000000000", "actividad_economica_principal_ciiu": "6411"}
    tercero.update(cambios.get("tercero", {}))
    erp = {"tercero": tercero, "cobertura": {"campos_ausentes": cambios.get("ausentes", [])},
           "pago": {"certificacion_bancaria": {"banco": "BANCO SINTETICO", "tipo_cuenta": "AHORROS", "numero_cuenta": "12345",
                                               "nombre_titular": "EMPRESA SINTETICA S.A.S."}},
           "alertas": [{"codigo": c} for c in cambios.get("alertas_erp", [])],
           "origen_de_campos": {"nit": {"origen": "extraido", "documento": "rut"}, "ica": {"origen": "manual", "documento": "rut"},
                                "tamano_empresa": {"origen": "ausente", "documento": "camara_comercio"}}}
    listas = {"personas_relacionadas": [{"numero_identificacion": n} for n in cambios.get("personas", ["11111111", "22222222"])],
              "alertas": [{"codigo": c} for c in cambios.get("alertas_listas", [])]}
    return {"listas": listas, "erp": erp}


def test_r13_personas_frente_a_la_verdad():
    vp = _cargar("validar_paquetes_kit")
    assert vp.personas_frente_a_la_verdad(_paquetes()["listas"], VERDAD) == (2, 2)
    assert vp.personas_frente_a_la_verdad(_paquetes(personas=["11111111"])["listas"], VERDAD) == (1, 2)


def test_r13_campos_con_origen_registrado():
    vp = _cargar("validar_paquetes_kit")
    assert vp.campos_con_origen(_paquetes()["erp"]) == (2, 3)          # «ausente» no cuenta como origen registrado


def test_r13_omisiones_silenciosas():
    vp = _cargar("validar_paquetes_kit")
    assert vp.omisiones_silenciosas(_paquetes(), VERDAD, con_banco=True) == []
    assert vp.omisiones_silenciosas(_paquetes(tercero={"direccion": None}), VERDAD, con_banco=True) == ["direccion"]
    assert vp.omisiones_silenciosas(_paquetes(tercero={"direccion": None}, ausentes=["direccion"]), VERDAD, con_banco=True) == []
    assert vp.omisiones_silenciosas(_paquetes(personas=["11111111"]), VERDAD, con_banco=True) == ["persona"]
    assert vp.omisiones_silenciosas(_paquetes(personas=["11111111"], alertas_listas=["PARTICIPACION_INCOMPLETA"]), VERDAD,
                                    con_banco=True) == []
    sin_cuenta = _paquetes()
    sin_cuenta["erp"]["pago"]["certificacion_bancaria"] = None
    assert vp.omisiones_silenciosas(sin_cuenta, VERDAD, con_banco=False) == []        # sin certificación no se le pide cuenta


def test_r13_esquemas_publicados_validan_un_paquete_del_prototipo():
    vp = _cargar("validar_paquetes_kit")
    sys.path.insert(0, os.path.join(RAIZ, "scripts"))
    sys.path.insert(0, os.path.join(RAIZ, "src"))
    import random
    import casos_sembrados as cs
    from idp_terceros.paquetes import construir_paquetes
    tramite = cs.materializar(cs.especificacion_limpia(random.Random(5), tipo="juridica"), 1)
    paquetes = construir_paquetes(tramite)
    esquemas = vp.cargar_esquemas()
    assert all(vp.errores_de_esquema(p, esquemas) == [] for p in paquetes.values())
    roto = dict(paquetes["erp"])
    del roto["estado"]
    assert vp.errores_de_esquema(roto, esquemas)
