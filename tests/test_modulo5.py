# -*- coding: utf-8 -*-
"""
Pruebas del Módulo 5 (ERP simulado y trazabilidad). Cada test usa su propia
base de datos SQLite en memoria (":memory:") -- nunca el archivo persistente
por defecto -- para que las pruebas sean independientes entre sí.
"""
import pytest

from idp_terceros import modulo5


@pytest.fixture
def conn():
    return modulo5.conectar_erp(":memory:")


def _payload(nit="900150015", **overrides):
    base = {
        "nit": nit, "tipo_persona": "juridica",
        "razon_social_o_nombre": "EMPRESA SINTETICA ALFA S.A.S.",
        "direccion": "CALLE FALSA 123", "ciudad": "Bogotá",
        "correo_electronico": "contacto@gruposas.ejemplo.test", "telefono": "3000000000",
        "actividad_economica_principal_ciiu": "6201",
        "banderas_tributarias": {"gran_contribuyente": False},
        "medio_pago": "transferencia", "tamano_empresa": "MICROEMPRESA",
        "exencion_camara_comercio": None,
    }
    base.update(overrides)
    return base


# ---------------------------------------------------------------------
# calcular_delta
# ---------------------------------------------------------------------

def test_delta_detecta_campos_cambiados():
    delta = modulo5.calcular_delta({"a": 1, "b": 2}, {"a": 1, "b": 3})
    assert len(delta) == 1
    assert delta[0]["campo"] == "b"


def test_delta_none_a_none_no_es_cambio():
    delta = modulo5.calcular_delta({}, {"a": None})
    assert delta == []


def test_delta_marca_impacto_alto_en_banderas_tributarias():
    delta = modulo5.calcular_delta(
        {"banderas_tributarias": {"gran_contribuyente": False}},
        {"banderas_tributarias": {"gran_contribuyente": True}},
    )
    assert delta[0]["impacto"] == "alto"


def test_delta_impacto_menor_por_defecto():
    delta = modulo5.calcular_delta({"direccion": "A"}, {"direccion": "B"})
    assert delta[0]["impacto"] == "menor"


# ---------------------------------------------------------------------
# registrar_en_erp
# ---------------------------------------------------------------------

def test_registrar_creacion(conn):
    resultado = modulo5.registrar_en_erp(conn, _payload(), "TRM-001")
    assert resultado["tipo_evento"] == "creacion"
    assert "exencion_camara_comercio" not in resultado["campos_modificados"]  # ya era None


def test_registrar_actualizacion_calcula_delta_correcto(conn):
    modulo5.registrar_en_erp(conn, _payload(), "TRM-001")
    resultado = modulo5.registrar_en_erp(conn, _payload(direccion="CARRERA NUEVA 456"), "TRM-002")
    assert resultado["tipo_evento"] == "actualizacion"
    assert resultado["campos_modificados"] == ["direccion"]


def test_registrar_persiste_banderas_tributarias_como_json_y_las_deserializa(conn):
    modulo5.registrar_en_erp(conn, _payload(), "TRM-001")
    tercero = modulo5._obtener_tercero(conn, "900150015")
    assert tercero["banderas_tributarias"] == {"gran_contribuyente": False}


def test_registrar_sin_nit_falla():
    conn = modulo5.conectar_erp(":memory:")
    with pytest.raises(ValueError):
        modulo5.registrar_en_erp(conn, _payload(nit=None), "TRM-001")


# ---------------------------------------------------------------------
# registrar_correccion_tramite
# ---------------------------------------------------------------------

def test_correccion_tramite_no_toca_el_maestro(conn):
    delta = modulo5.registrar_correccion_tramite(
        conn, "TRM-003", version_nueva=2,
        datos_version_anterior={"correo_electronico": "viejo@x.com"},
        datos_version_nueva={"correo_electronico": "nuevo@x.com"},
    )
    assert len(delta) == 1
    assert modulo5._obtener_tercero(conn, "900150015") is None


# ---------------------------------------------------------------------
# consultar_trazabilidad
# ---------------------------------------------------------------------

def test_consultar_trazabilidad_filtra_por_codigo_tramite(conn):
    modulo5.registrar_en_erp(conn, _payload(), "TRM-001")
    modulo5.registrar_en_erp(conn, _payload(nit="111222333"), "TRM-002")
    eventos = modulo5.consultar_trazabilidad(conn, codigo_tramite="TRM-001")
    assert all(e["codigo_tramite"] == "TRM-001" for e in eventos)
    assert len(eventos) > 0


def test_consultar_trazabilidad_filtra_por_nit(conn):
    modulo5.registrar_en_erp(conn, _payload(), "TRM-001")
    modulo5.registrar_en_erp(conn, _payload(nit="111222333"), "TRM-002")
    eventos = modulo5.consultar_trazabilidad(conn, nit="900150015")
    assert all(e["nit"] == "900150015" for e in eventos)


# ---------------------------------------------------------------------
# procesar_decision_modulo4 — integración Módulo 4 -> Módulo 5
# ---------------------------------------------------------------------

def test_aprobacion_automatica_si_escribe_en_erp(conn):
    resultado_m4 = {"enrutamiento": {"decision": "aprobacion_automatica", "motivo": "score alto"}}
    resultado = modulo5.procesar_decision_modulo4(conn, _payload(), "TRM-001", resultado_m4)
    assert resultado["registrado_en_erp"] is True
    assert modulo5._obtener_tercero(conn, "900150015") is not None


def test_revision_humana_no_toca_el_erp(conn):
    resultado_m4 = {"enrutamiento": {"decision": "revision_humana", "motivo": "score bajo"}}
    resultado = modulo5.procesar_decision_modulo4(conn, _payload(), "TRM-001", resultado_m4)
    assert resultado["registrado_en_erp"] is False
    assert modulo5._obtener_tercero(conn, "900150015") is None
