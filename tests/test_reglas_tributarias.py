# -*- coding: utf-8 -*-
"""
Matriz de reglas de negocio tributario sobre la casilla 53 del RUT. Datos sintéticos: ningún RUT real.

Los cinco escenarios de la matriz de trabajo se prueban aquí. Dos difieren de lo que proponía esa matriz
porque el instructivo oficial de la DIAN (IN-CAC-0237 v3) no sostiene el rechazo automático: la ausencia de
los códigos 42 y 07 en una persona jurídica genera ALERTA para contabilidad, no un error de bloqueo.
"""
import pytest

from idp_terceros import modulo1
from idp_terceros.modulo1 import (
    ACCION_RECHAZAR, ACCION_REVISION, REGLAS_TRIBUTARIAS, SEVERIDAD_ALERTA, SEVERIDAD_BLOQUEO,
    evaluar_reglas_tributarias, hallazgos_tributarios, motivos_revision_obligatoria,
)


def _ids(hallazgos, severidad=None):
    return {h["id"] for h in hallazgos if severidad is None or h["severidad"] == severidad}


def _tramite(tipo, codigos):
    return {
        "flujo": modulo1.FLUJO_VINCULACION, "tipo_persona_esperado": tipo,
        "rut_resultado": {"tipo_persona": tipo, "responsabilidades": [{"codigo": c} for c in codigos]},
    }


# ---------------------------------------------------------------------
# Los cinco escenarios de la matriz de trabajo
# ---------------------------------------------------------------------

def test_escenario_1_persona_natural_ordinaria_no_responsable_de_iva_pasa():
    assert evaluar_reglas_tributarias("natural", ["05", "49"]) == []


def test_escenario_2_persona_juridica_comercializadora_pasa():
    assert evaluar_reglas_tributarias("juridica", ["05", "07", "42", "48", "52"]) == []


def test_escenario_3_persona_natural_en_regimen_especial_se_bloquea():
    hallazgos = evaluar_reglas_tributarias("natural", ["04", "49"])
    assert _ids(hallazgos, SEVERIDAD_BLOQUEO) == {"RT-04"}
    assert "Persona natural no puede pertenecer al Régimen Tributario Especial (04)" in hallazgos[0]["mensaje"].replace(
        "Una persona natural", "Persona natural")


def test_escenario_4_juridica_sin_42_ni_07_genera_alerta_y_no_bloqueo():
    hallazgos = evaluar_reglas_tributarias("juridica", ["05", "48"])
    assert _ids(hallazgos) == {"RT-09", "RT-10"}
    assert _ids(hallazgos, SEVERIDAD_BLOQUEO) == set()


def test_escenario_5_choque_de_renta_entre_ordinario_y_simple_se_bloquea():
    hallazgos = evaluar_reglas_tributarias("juridica", ["05", "47", "48", "42", "07"])
    assert _ids(hallazgos, SEVERIDAD_BLOQUEO) == {"RT-01"}


# ---------------------------------------------------------------------
# Otras reglas de la matriz
# ---------------------------------------------------------------------

def test_iva_responsable_y_no_responsable_no_coexisten():
    assert "RT-02" in _ids(evaluar_reglas_tributarias("natural", ["05", "48", "49"]), SEVERIDAD_BLOQUEO)


def test_codigo_49_en_persona_juridica_se_bloquea_y_el_mensaje_orienta_al_53():
    hallazgos = evaluar_reglas_tributarias("juridica", ["05", "07", "42", "49"])
    assert "RT-03" in _ids(hallazgos, SEVERIDAD_BLOQUEO)
    assert "53" in next(h for h in hallazgos if h["id"] == "RT-03")["mensaje"]


def test_una_persona_juridica_puede_no_tener_ningun_codigo_de_iva():
    # Actividades excluidas del IVA: no hay 48, 49 ni 53, y no es un error.
    assert evaluar_reglas_tributarias("juridica", ["05", "07", "42"]) == []


def test_codigo_53_exige_persona_juridica_y_regimen_simple():
    assert "RT-05" in _ids(evaluar_reglas_tributarias("natural", ["47", "53"]), SEVERIDAD_BLOQUEO)
    assert _ids(evaluar_reglas_tributarias("juridica", ["47", "07", "42", "53"])) == set()
    assert "RT-06" in _ids(evaluar_reglas_tributarias("juridica", ["05", "07", "42", "53"]), SEVERIDAD_ALERTA)


def test_regimen_especial_con_ordinario_o_simple_es_alerta():
    assert "RT-07" in _ids(evaluar_reglas_tributarias("juridica", ["04", "05", "07", "42"]), SEVERIDAD_ALERTA)
    assert "RT-08" in _ids(evaluar_reglas_tributarias("juridica", ["04", "47", "07", "42"]), SEVERIDAD_ALERTA)


def test_autorretenedor_en_persona_natural_es_alerta():
    assert "RT-11" in _ids(evaluar_reglas_tributarias("natural", ["05", "15"]), SEVERIDAD_ALERTA)
    assert _ids(evaluar_reglas_tributarias("juridica", ["05", "07", "42", "15"])) == set()


def test_sin_codigos_extraidos_no_se_acusa_ausencia_de_obligaciones():
    # Sin ningún código es más probable una falla de extracción que un RUT vacío.
    assert evaluar_reglas_tributarias("juridica", []) == []
    assert evaluar_reglas_tributarias("juridica", None) == []


def test_sin_tipo_de_persona_las_reglas_que_lo_necesitan_no_se_evaluan():
    assert evaluar_reglas_tributarias(None, ["49", "04"]) == []
    assert _ids(evaluar_reglas_tributarias(None, ["48", "49"])) == {"RT-02"}


# ---------------------------------------------------------------------
# La matriz como configuración
# ---------------------------------------------------------------------

def test_la_matriz_esta_bien_formada_y_cada_regla_cita_su_fuente():
    ids = [r["id"] for r in REGLAS_TRIBUTARIAS]
    assert len(ids) == len(set(ids))
    for r in REGLAS_TRIBUTARIAS:
        assert r["severidad"] in (SEVERIDAD_BLOQUEO, SEVERIDAD_ALERTA)
        assert r["respaldo"] in {"explicito", "definicional", "implicito", "parcial", "propuesta_usuario"}
        assert r["mensaje"] and r["fuente"]


def test_toda_regla_de_bloqueo_tiene_respaldo_en_el_instructivo():
    # Una combinación solo detiene el envío si no depende de una propuesta sin respaldo localizado.
    for r in REGLAS_TRIBUTARIAS:
        if r["severidad"] == SEVERIDAD_BLOQUEO:
            assert r["respaldo"] in {"explicito", "definicional", "implicito"}, r["id"]


def test_todos_los_codigos_de_la_matriz_existen_en_el_catalogo_oficial():
    from idp_terceros.rut import CATALOGO_RESPONSABILIDADES
    for r in REGLAS_TRIBUTARIAS:
        usados = set(r.get("codigos", ())) | {r[k] for k in ("codigo", "requiere") if k in r}
        assert usados <= set(CATALOGO_RESPONSABILIDADES), (r["id"], usados - set(CATALOGO_RESPONSABILIDADES))


def test_un_tipo_de_regla_desconocido_falla_en_voz_alta():
    with pytest.raises(ValueError):
        evaluar_reglas_tributarias("natural", ["05"], reglas=[{"id": "X", "tipo": "inventado"}])


# ---------------------------------------------------------------------
# Conexión con el trámite
# ---------------------------------------------------------------------

def test_un_bloqueo_detiene_el_envio_del_tramite():
    tramite = _tramite("natural", ["04", "49"])
    problemas = modulo1._documentos_no_aptos_para_envio(tramite)
    assert any("RT-04" in p for p in problemas)
    assert motivos_revision_obligatoria(tramite) == []


def test_una_alerta_va_a_revision_de_contabilidad_sin_bloquear_el_envio():
    tramite = _tramite("juridica", ["05", "48"])
    assert modulo1._documentos_no_aptos_para_envio(tramite) == []
    motivos = motivos_revision_obligatoria(tramite)
    assert any("Contabilidad (RT-09)" in m for m in motivos) and any("Contabilidad (RT-10)" in m for m in motivos)


def test_un_tramite_sin_hallazgos_no_agrega_nada():
    tramite = _tramite("juridica", ["05", "07", "42", "48", "52"])
    assert hallazgos_tributarios(tramite) == []
    assert modulo1._documentos_no_aptos_para_envio(tramite) == []
    assert motivos_revision_obligatoria(tramite) == []


def test_la_accion_por_severidad_es_configurable(monkeypatch):
    monkeypatch.setitem(modulo1.ACCION_TRIBUTARIA_POR_SEVERIDAD, SEVERIDAD_BLOQUEO, ACCION_REVISION)
    tramite = _tramite("natural", ["04", "49"])
    assert modulo1._documentos_no_aptos_para_envio(tramite) == []
    assert any("RT-04" in m for m in motivos_revision_obligatoria(tramite))
    monkeypatch.setitem(modulo1.ACCION_TRIBUTARIA_POR_SEVERIDAD, SEVERIDAD_ALERTA, ACCION_RECHAZAR)
    assert any("RT-09" in p for p in modulo1._documentos_no_aptos_para_envio(_tramite("juridica", ["05", "48"])))


def test_tramite_sin_rut_no_produce_hallazgos():
    assert hallazgos_tributarios({"flujo": modulo1.FLUJO_VINCULACION}) == []
