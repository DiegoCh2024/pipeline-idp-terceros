# -*- coding: utf-8 -*-
"""
Pruebas del Módulo 1 (extensión): revisión manual, tipificación y mejora
continua. Cada test que necesita el ERP usa su propia base de datos SQLite
en memoria; los que necesitan un trámite usan un código único por test para
no interferir con el diccionario TRAMITES compartido (estado global del
prototipo, igual que en el resto del Módulo 1).
"""
import itertools

import pytest

from idp_terceros import modulo7
from idp_terceros.modulo1 import TRAMITES

_contador_codigos = itertools.count(1)


def _codigo_unico():
    return f"TRM-TEST-{next(_contador_codigos):04d}"


def _tramite_base(**overrides):
    base = {
        "codigo": overrides.get("codigo", "TRM-BASE"),
        "rut_resultado": {
            "campos": {
                "nit": {"valor": "000000000"},
                "razon_social": {"valor": "EMPRESA SINTETICA ALFA S.A.S."},
            },
            "representantes": [], "socios": [],
        },
        "cc_resultado": None, "cert_bancaria_resultado": None,
        "reporte_cruce": {"discrepancias_para_revision": []},
        "resultado_modulo4": {"compliance": {"coincidencia": False}, "score_extraccion": {"score": 60.0}},
        "rut_archivo_ruta": None, "cc_archivo_ruta": None, "cb_archivo_ruta": None,
        "estado": "pendiente_revision_humana",
    }
    base.update(overrides)
    return base


@pytest.fixture
def conn():
    return modulo7.conectar_erp(":memory:")


# ---------------------------------------------------------------------
# CATALOGO_TIPIFICACION_REVISION
# ---------------------------------------------------------------------

def test_catalogo_no_esta_vacio_y_tiene_otro():
    assert len(modulo7.CATALOGO_TIPIFICACION_REVISION) > 5
    assert "OTRO" in modulo7.CATALOGO_TIPIFICACION_REVISION


# ---------------------------------------------------------------------
# detectar_telefono_sin_indicativo
# ---------------------------------------------------------------------

def test_telefono_7_digitos_alerta():
    resultado = modulo7.detectar_telefono_sin_indicativo("3145551")
    assert resultado["alerta"] is True
    assert resultado["tipificacion"] == "TELEFONO_SIN_INDICATIVO"


def test_telefono_10_digitos_no_alerta():
    assert modulo7.detectar_telefono_sin_indicativo("3145551234")["alerta"] is False


def test_telefono_vacio_no_alerta():
    assert modulo7.detectar_telefono_sin_indicativo(None)["alerta"] is False
    assert modulo7.detectar_telefono_sin_indicativo("")["alerta"] is False


# ---------------------------------------------------------------------
# sugerir_tipificaciones
# ---------------------------------------------------------------------

def test_sugiere_por_discrepancia_de_razon_social():
    tramite = _tramite_base(reporte_cruce={
        "discrepancias_para_revision": [{"campo": "razon_social", "coincide": False}],
    })
    sugerencias = modulo7.sugerir_tipificaciones(tramite)
    assert any(s["tipificacion"] == "DISCREPANCIA_RAZON_SOCIAL" for s in sugerencias)


def test_sugiere_por_compliance():
    tramite = _tramite_base(resultado_modulo4={"compliance": {"coincidencia": True}})
    sugerencias = modulo7.sugerir_tipificaciones(tramite)
    assert any(s["tipificacion"] == "COMPLIANCE_COINCIDENCIA" for s in sugerencias)


def test_sugiere_por_telefono_sin_indicativo():
    tramite = _tramite_base()
    tramite["rut_resultado"]["campos"]["telefono_1"] = {"valor": "3145551"}
    sugerencias = modulo7.sugerir_tipificaciones(tramite)
    assert any(s["tipificacion"] == "TELEFONO_SIN_INDICATIVO" for s in sugerencias)


def test_sin_senales_no_sugiere_nada():
    assert modulo7.sugerir_tipificaciones(_tramite_base()) == []


# ---------------------------------------------------------------------
# registrar_revision_manual / contar_tipificaciones
# ---------------------------------------------------------------------

def test_contar_tipificaciones_vacio_al_inicio(conn):
    assert modulo7.contar_tipificaciones(conn) == {}


def test_contar_tipificaciones_cuenta_recurrencia(conn):
    modulo7.registrar_revision_manual(conn, "TRM-1", "000000000", "devuelto", ["TELEFONO_SIN_INDICATIVO"], "obs", "Ana")
    modulo7.registrar_revision_manual(conn, "TRM-2", "800111222", "devuelto", ["TELEFONO_SIN_INDICATIVO", "OTRO"], "obs", "Ana")
    conteo = modulo7.contar_tipificaciones(conn)
    assert conteo["TELEFONO_SIN_INDICATIVO"] == 2
    assert conteo["OTRO"] == 1


def test_contar_tipificaciones_filtra_por_decision(conn):
    modulo7.registrar_revision_manual(conn, "TRM-1", "000000000", "devuelto", ["OTRO"], "obs", "Ana")
    modulo7.registrar_revision_manual(conn, "TRM-2", "800111222", "aprobado", ["OTRO"], "obs", "Ana")
    assert modulo7.contar_tipificaciones(conn, decision="devuelto")["OTRO"] == 1


# ---------------------------------------------------------------------
# obtener_tramites_pendientes_revision / obtener_detalle_revision
# ---------------------------------------------------------------------

def test_obtener_detalle_revision_incluye_sugerencias():
    codigo = _codigo_unico()
    TRAMITES[codigo] = _tramite_base(codigo=codigo)
    assert codigo in modulo7.obtener_tramites_pendientes_revision()
    detalle = modulo7.obtener_detalle_revision(codigo)
    assert detalle["codigo"] == codigo
    assert "sugerencias_tipificacion" in detalle


def test_obtener_detalle_revision_tramite_inexistente():
    assert modulo7.obtener_detalle_revision("NO-EXISTE-123") is None


# ---------------------------------------------------------------------
# decidir_revision_manual
# ---------------------------------------------------------------------

def test_decidir_revision_devuelto_sin_tipificacion_falla(conn):
    codigo = _codigo_unico()
    TRAMITES[codigo] = _tramite_base(codigo=codigo)
    resultado = modulo7.decidir_revision_manual(conn, codigo, "devuelto", [], "obs", "Ana")
    assert "error" in resultado


def test_decidir_revision_devuelto_no_toca_el_erp(conn):
    codigo = _codigo_unico()
    TRAMITES[codigo] = _tramite_base(codigo=codigo)
    resultado = modulo7.decidir_revision_manual(conn, codigo, "devuelto", ["OTRO"], "obs", "Ana")
    assert resultado["registrado_en_erp"] is False
    assert TRAMITES[codigo]["estado"] == "devuelto_para_correccion"


def test_decidir_revision_aprobado_escribe_en_erp(conn):
    codigo = _codigo_unico()
    TRAMITES[codigo] = _tramite_base(codigo=codigo)
    resultado = modulo7.decidir_revision_manual(conn, codigo, "aprobado", [], "todo correcto", "Ana")
    assert resultado["registrado_en_erp"] is True
    assert TRAMITES[codigo]["estado"] == "aprobado_manual"


def test_aprobar_un_tramite_sin_rut_devuelve_un_error_y_no_escribe_nada(conn):
    """Hallado en una prueba en Colab: aprobar un trámite sin NIT terminaba en una excepción, después de anotar la
    revisión como aprobada y de marcar la hora de decisión."""
    codigo = _codigo_unico()
    base = _tramite_base(codigo=codigo)
    base["rut_resultado"] = None  # el proveedor nunca cargó el RUT
    TRAMITES[codigo] = base
    resultado = modulo7.decidir_revision_manual(conn, codigo, "aprobado", [], "obs", "Ana")
    assert "RUT" in resultado["error"]
    assert "t_decision_final" not in TRAMITES[codigo]
    assert TRAMITES[codigo]["estado"] == "pendiente_revision_humana"
    assert modulo7.contar_tipificaciones(conn) == {}
    assert conn.execute("SELECT COUNT(*) FROM revision_manual").fetchone()[0] == 0


def test_devolver_un_tramite_sin_rut_si_se_permite(conn):
    codigo = _codigo_unico()
    base = _tramite_base(codigo=codigo)
    base["rut_resultado"] = None
    TRAMITES[codigo] = base
    resultado = modulo7.decidir_revision_manual(conn, codigo, "devuelto", ["DOCUMENTO_INCOMPLETO"], "falta el RUT", "Ana")
    assert resultado["registrado_en_erp"] is False


def test_decidir_revision_tramite_inexistente(conn):
    resultado = modulo7.decidir_revision_manual(conn, "NO-EXISTE-456", "aprobado", [], "", "Ana")
    assert "error" in resultado


def test_decidir_revision_decision_invalida(conn):
    codigo = _codigo_unico()
    TRAMITES[codigo] = _tramite_base(codigo=codigo)
    with pytest.raises(ValueError):
        modulo7.decidir_revision_manual(conn, codigo, "otra_cosa", [], "", "Ana")


# ---------------------------------------------------------------------
# procesar_cierre_completo — integración Módulo 1 + 3 + 4 + 5
# ---------------------------------------------------------------------

def test_procesar_cierre_completo_bloquea_documentos_rechazados():
    codigo = _codigo_unico()
    TRAMITES[codigo] = {
        "codigo": codigo,
        "rut_resultado": {"estado": "RECHAZADO", "mensaje_usuario": "RUT vencido"},
        "cc_resultado": None, "cert_bancaria_resultado": None,
    }
    resultado = modulo7.procesar_cierre_completo(codigo, "Juan Perez", "Gerente", True)
    assert "error" in resultado
    assert TRAMITES[codigo].get("estado") != "pendiente_revision_humana"


def test_procesar_cierre_completo_marca_pendiente_revision():
    codigo = _codigo_unico()
    TRAMITES[codigo] = {
        "codigo": codigo,
        "rut_resultado": {
            "tipo_persona": "juridica", "estado": "OK", "estado_actual": [],
            "representantes": [], "socios": [],
            "campos": {"nit": {"valor": "000000000"}, "razon_social": {"valor": "X SAS"}},
        },
        "cc_resultado": None, "cert_bancaria_resultado": None,
        "medio_pago": "tarjeta_credito",
    }
    resultado = modulo7.procesar_cierre_completo(codigo, "Juan Perez", "Gerente", True)
    assert "revision" in resultado
    assert TRAMITES[codigo]["estado"] == "pendiente_revision_humana"
