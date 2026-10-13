# -*- coding: utf-8 -*-
"""
La aprobación automática exige, además del score, que los paquetes de salida estén en un estado permitido (por defecto,
solo LISTO). Todo es sintético: los documentos los genera scripts/generar_documentos_sinteticos.py.

Motivo (docs/umbral-aprobacion-automatica.md): el score casi no varía con la calidad del documento, y sin esta condición
un trámite con un paquete con alertas, por ejemplo con la cédula de un representante distinta entre el RUT y la cámara de
comercio, se aprobaba solo y se escribía en el ERP.
"""
import os
import sys
import types

import pytest

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(AQUI), "scripts"))
import generar_documentos_sinteticos as gen  # noqa: E402

from idp_terceros import modulo1, modulo4, modulo5, modulo7  # noqa: E402
from idp_terceros.modulo1 import FLUJO_GESTION_INTERNA, TRAMITES  # noqa: E402


# ---------------------------------------------------------------------
# Unidad
# ---------------------------------------------------------------------
def _paquete(estado, *codigos):
    return {"estado": estado, "alertas": [{"codigo": c} for c in codigos]}


def test_motivos_por_paquetes_vacio_si_ambos_estan_listos_o_no_hay_paquetes():
    assert modulo4.motivos_por_paquetes({"listas": _paquete("LISTO"), "erp": _paquete("LISTO")}) == []
    assert modulo4.motivos_por_paquetes(None) == []


def test_motivos_por_paquetes_nombra_el_paquete_su_estado_y_las_alertas():
    motivos = modulo4.motivos_por_paquetes({
        "listas": _paquete("LISTO_CON_ALERTAS", "PERSONA_EN_UNA_SOLA_FUENTE"),
        "erp": _paquete("NO_LISTO", "TRANSFERENCIA_SIN_CUENTA", "CAMPO_AUSENTE"),
    })
    assert len(motivos) == 2
    assert "listas" in motivos[0] and "LISTO_CON_ALERTAS" in motivos[0] and "PERSONA_EN_UNA_SOLA_FUENTE" in motivos[0]
    assert "ERP" in motivos[1] and "NO_LISTO" in motivos[1] and "CAMPO_AUSENTE" in motivos[1]


def test_los_estados_permitidos_son_configurables(monkeypatch):
    paquetes = {"listas": _paquete("LISTO"), "erp": _paquete("LISTO_CON_ALERTAS", "CAMPO_AUSENTE")}
    assert modulo4.motivos_por_paquetes(paquetes)
    monkeypatch.setattr(modulo4, "ESTADOS_PAQUETE_QUE_PERMITEN_APROBACION_AUTOMATICA", ("LISTO", "LISTO_CON_ALERTAS"))
    assert modulo4.motivos_por_paquetes(paquetes) == []
    # un paquete bloqueado nunca se permite, aunque se relaje
    assert modulo4.motivos_por_paquetes({"erp": _paquete("NO_LISTO")})


def test_un_score_suficiente_no_aprueba_si_los_paquetes_no_lo_permiten():
    sin = modulo4.decidir_enrutamiento(95.0, {"coincidencia": False})
    con = modulo4.decidir_enrutamiento(95.0, {"coincidencia": False}, motivos_paquetes=["paquete para el ERP: NO_LISTO"])
    assert sin["decision"] == "aprobacion_automatica"
    assert con["decision"] == "revision_humana" and con["motivos_paquetes"] == ["paquete para el ERP: NO_LISTO"]
    assert "paquete para el ERP" in con["motivo"]


def test_un_score_insuficiente_sigue_yendo_a_revision_por_el_score():
    d = modulo4.decidir_enrutamiento(80.0, {"coincidencia": False}, motivos_paquetes=["paquete para listas: NO_LISTO"])
    assert d["decision"] == "revision_humana" and "por debajo del umbral" in d["motivo"]


def test_la_coincidencia_en_listas_y_la_revision_obligatoria_ganan_sobre_los_paquetes():
    assert modulo4.decidir_enrutamiento(99.0, {"coincidencia": True}, motivos_paquetes=["x"])["decision"] == "revision_humana"
    d = modulo4.decidir_enrutamiento(99.0, {"coincidencia": False}, ["RUT: documento vencido"], ["x"])
    assert d["revision_humana_obligatoria"] is True


# ---------------------------------------------------------------------
# De punta a punta, con documentos sintéticos
# ---------------------------------------------------------------------
@pytest.fixture(scope="module")
def documentos(tmp_path_factory):
    carpeta = tmp_path_factory.mktemp("sinteticos")
    verdad = gen.generar(51, 1, str(carpeta), tipo="juridica")[0]
    return str(carpeta) + os.sep, verdad


@pytest.fixture
def cierre(monkeypatch, documentos):
    carpeta, v = documentos
    monkeypatch.setattr(modulo7, "_conexion_erp_hilo", lambda: modulo5.conectar_erp(":memory:"))

    def archivo(clave):
        return types.SimpleNamespace(name=carpeta + v["archivos"][clave])

    def correr(medio_pago, cedula_distinta=False):
        modulo1.generar_invitacion(v["nit"], "juridica", "ref", "proveedor", None, FLUJO_GESTION_INTERNA, "Analista", None)
        codigo = list(TRAMITES)[-1]
        modulo1.abrir_tramite_ui(codigo)
        modulo1.cargar_rut(codigo, archivo("rut"))
        modulo1.cargar_camara_comercio(codigo, archivo("camara"))
        modulo1.seleccionar_medio_pago(codigo, medio_pago)
        if medio_pago == "transferencia":
            modulo1.cargar_certificacion_bancaria(codigo, archivo("certificacion_bancaria"))
        if cedula_distinta:
            TRAMITES[codigo]["cc_resultado"]["representantes"][0]["numero_identificacion"] = "10000000"
        return codigo, modulo7.procesar_cierre_completo(codigo, "Analista", "Cargo", True, True, "contrato", None)

    return correr


def test_un_tramite_limpio_pagado_con_tarjeta_se_aprueba_solo(cierre):
    codigo, r = cierre("tarjeta_credito")
    assert r["paquetes"]["listas"]["estado"] == "LISTO" and r["paquetes"]["erp"]["estado"] == "LISTO"
    assert r["revision"]["decision"] == "aprobacion_automatica" and TRAMITES[codigo]["estado"] == "aprobado_automatico"


def test_una_cedula_distinta_entre_rut_y_camara_ya_no_se_aprueba_sola_ni_se_escribe_en_el_erp(cierre):
    codigo, r = cierre("tarjeta_credito", cedula_distinta=True)
    assert r["revision"]["score_extraccion"]["score"] >= modulo4.UMBRAL_APROBACION_AUTOMATICA  # el score solo no lo detecta
    assert r["paquetes"]["listas"]["estado"] != "LISTO"
    assert r["revision"]["decision"] == "revision_humana"
    assert any("PERSONA_EN_UNA_SOLA_FUENTE" in m for m in r["revision"]["motivos_paquetes"])
    assert TRAMITES[codigo]["estado"] == "pendiente_revision_humana" and "resultado_erp" not in TRAMITES[codigo]


def test_el_pago_por_transferencia_va_a_revision_porque_el_numero_de_cuenta_se_lee_con_confianza_baja(cierre):
    """Consecuencia buscada: el número de cuenta es un campo de alto riesgo y lo confirma una persona."""
    _, r = cierre("transferencia")
    assert r["paquetes"]["erp"]["estado"] == "LISTO_CON_ALERTAS"
    assert r["revision"]["decision"] == "revision_humana"
    assert any("CAMPO_CRITICO_CONFIANZA_BAJA" in m for m in r["revision"]["motivos_paquetes"])


def test_relajando_los_estados_permitidos_la_transferencia_se_aprueba_por_el_score(monkeypatch, cierre):
    monkeypatch.setattr(modulo4, "ESTADOS_PAQUETE_QUE_PERMITEN_APROBACION_AUTOMATICA", ("LISTO", "LISTO_CON_ALERTAS"))
    _, r = cierre("transferencia")
    assert r["revision"]["decision"] == "aprobacion_automatica"


# ---------------------------------------------------------------------
# T5 del plan de cierre de brechas: la verificación de paquetes no depende de globals()
# ---------------------------------------------------------------------
def test_un_paquete_no_listo_nunca_se_aprueba_solo_aunque_el_score_alcance(monkeypatch, cierre):
    monkeypatch.setattr(modulo7, "construir_paquetes",
                        lambda tramite: {"listas": _paquete("LISTO"), "erp": _paquete("NO_LISTO", "CAMPO_AUSENTE")})
    codigo, r = cierre("tarjeta_credito")
    assert r["revision"]["score_extraccion"]["score"] >= modulo4.UMBRAL_APROBACION_AUTOMATICA
    assert r["revision"]["decision"] == "revision_humana"
    assert TRAMITES[codigo]["estado"] == "pendiente_revision_humana" and "resultado_erp" not in TRAMITES[codigo]


def test_si_falta_construir_paquetes_el_cierre_falla_en_voz_alta_y_no_aprueba(monkeypatch, cierre):
    """Antes, sin ese nombre en globals() el cierre seguía sin paquetes y podía aprobar automáticamente."""
    monkeypatch.delattr(modulo7, "construir_paquetes")
    antes = set(TRAMITES)
    with pytest.raises(NameError):
        cierre("tarjeta_credito")
    nuevos = set(TRAMITES) - antes
    assert nuevos and all(TRAMITES[c]["estado"] != "aprobado_automatico" for c in nuevos)
