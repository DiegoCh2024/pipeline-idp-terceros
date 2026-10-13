# -*- coding: utf-8 -*-
"""T4 del plan de cierre de brechas: el consecutivo de trámites sale de SQLite y no se reinicia con el runtime.

Defecto que corrige: el contador vivía en memoria y se reiniciaba con el runtime, mientras la base del Módulo 5 y el
repositorio documental persisten: tras un reinicio se reutilizaba TRM-000001 y los trámites nuevos pisaban a los viejos.
"""
import sqlite3

import pytest

from idp_terceros import modulo1, modulo5


@pytest.fixture(autouse=True)
def _base_propia_y_tramites_vacios(tmp_path, monkeypatch):
    """Cada prueba parte de una base nueva y sin trámites en memoria; al terminar, la memoria vuelve a quedar vacía."""
    monkeypatch.setattr(modulo5, "RUTA_BASE_DATOS_ERP", str(tmp_path / "erp_prueba.db"))
    modulo1.TRAMITES.clear()
    yield
    modulo1.TRAMITES.clear()


def _crear_tramite(nit="900123456"):
    modulo1.generar_invitacion(nit, "juridica", "EMPRESA SINTETICA", "proveedor", "proveedor@ejemplo.test")


def _simular_reinicio_del_runtime():
    """El runtime pierde toda la memoria; la base de datos y el repositorio quedan en disco."""
    modulo1.TRAMITES.clear()


def _codigos_creados():
    return list(modulo1.TRAMITES)


def test_tras_un_reinicio_no_se_reutiliza_el_codigo():
    _crear_tramite()
    primeros = _codigos_creados()
    _simular_reinicio_del_runtime()
    _crear_tramite("900123457")
    segundos = _codigos_creados()
    assert len(primeros) == 1 and len(segundos) == 1
    assert primeros[0] != segundos[0]


def test_los_codigos_son_consecutivos_y_salen_de_sqlite():
    for nit in ("900123456", "900123457", "900123458"):
        _crear_tramite(nit)
    codigos = sorted(modulo1.TRAMITES)
    numeros = [int(c.split("-")[1]) for c in codigos]
    assert numeros == list(range(numeros[0], numeros[0] + 3))
    conn = sqlite3.connect(modulo5.RUTA_BASE_DATOS_ERP)
    try:
        filas = conn.execute("SELECT id, codigo FROM tramites ORDER BY id").fetchall()
    finally:
        conn.close()
    assert [f[1] for f in filas] == codigos
    assert [f[0] for f in filas] == numeros


def test_el_formato_del_codigo_no_cambia():
    codigo = modulo5.siguiente_codigo_tramite()
    assert codigo.startswith("TRM-") and len(codigo) == len("TRM-000001")


def test_dos_conexiones_no_generan_el_mismo_codigo():
    a = modulo5.siguiente_codigo_tramite()
    b = modulo5.siguiente_codigo_tramite()
    assert a != b
