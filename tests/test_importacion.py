# -*- coding: utf-8 -*-
"""T5 del plan de cierre de brechas: cada módulo de src/idp_terceros se importa solo y una función de cada uno corre con
datos mínimos. Detecta los NameError por dependencias que en el cuaderno se resuelven por el estado del kernel (nombres
definidos en otra celda) y que en el paquete importable no existen."""
import importlib
import pkgutil

import pytest

import idp_terceros

MODULOS = sorted(m.name for m in pkgutil.iter_modules(idp_terceros.__path__) if m.name != "datos")


@pytest.mark.parametrize("nombre", MODULOS)
def test_cada_modulo_se_importa_por_separado(nombre):
    importlib.import_module(f"idp_terceros.{nombre}")


def test_hay_modulos_que_probar():
    assert {"rut", "camara_comercio", "certificacion_bancaria", "modulo1", "modulo3", "modulo4", "modulo5", "modulo6",
            "modulo7", "paquetes"} <= set(MODULOS)


def test_una_funcion_de_cada_modulo_corre_con_datos_minimos(tmp_path):
    from idp_terceros import (camara_comercio, certificacion_bancaria, modulo1, modulo3, modulo4, modulo5, modulo6,
                              modulo7, paquetes, rut)

    assert rut.calcular_dv_nit("900123456") in range(10)
    assert camara_comercio.validar_ultimo_ano_renovado(2026)
    assert certificacion_bancaria._extraer_banco("Bancolombia S.A.") == "BANCOLOMBIA"
    assert modulo1.politica_vigencia_del_tramite({"flujo": modulo1.FLUJO_VINCULACION})
    assert modulo3.normalizar_texto_comparacion("  Ñandú  S.A.S. ") == modulo3.normalizar_texto_comparacion("NANDU SAS")
    assert modulo4.decidir_enrutamiento(50.0, {"coincidencia": False})["decision"] == "revision_humana"
    conn = modulo5.conectar_erp(str(tmp_path / "erp.db"))
    assert modulo5.consultar_trazabilidad(conn) == []
    conn.close()
    assert modulo6.siguiente_version_documento(str(tmp_path / "repo"), "900123456", "TRM-000001", "rut") == 1
    assert modulo7.motivos_por_paquetes is not None
    assert callable(paquetes.construir_paquetes)
