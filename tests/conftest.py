# -*- coding: utf-8 -*-
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(RAIZ, "src")
if SRC not in sys.path:
    sys.path.insert(0, SRC)


import pytest  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def _base_de_datos_erp_de_la_sesion(tmp_path_factory):
    """Una base del Módulo 5 por sesión de pruebas: el consecutivo de trámites sale de SQLite (T4) y así no se escribe en
    el erp_simulado.db del repositorio. Dentro de la sesión los códigos siguen siendo únicos, como con el contador anterior."""
    from idp_terceros import modulo5
    anterior = modulo5.RUTA_BASE_DATOS_ERP
    modulo5.RUTA_BASE_DATOS_ERP = str(tmp_path_factory.mktemp("erp") / "erp_sesion.db")
    yield
    modulo5.RUTA_BASE_DATOS_ERP = anterior
