# -*- coding: utf-8 -*-
"""
Pruebas del Módulo 1 (prototipo interactivo): generación de invitación y
construcción del payload consolidado para ERP/Compliance.
"""
from idp_terceros import modulo1


def _tramite_minimo(codigo="TRM-TEST01"):
    return {
        "codigo": codigo,
        "rut_resultado": {
            "tipo_persona": "juridica",
            "campos": {
                "nit": {"valor": "000000000"},
                "dv": {"valor": "8"},
                "razon_social": {"valor": "EMPRESA SINTETICA ALFA S.A.S."},
            },
            "banderas_tributarias": {"gran_contribuyente": False},
            "representantes": [{"nombre": "Juan Pérez"}],
            "socios": [],
            "responsabilidades": [],
        },
        "cc_resultado": None,
        "cert_bancaria_resultado": None,
        "medio_pago": "transferencia",
        "cc_exencion": None,
    }


def test_generar_invitacion_nit_nuevo():
    mensaje, _ = modulo1.generar_invitacion(
        nit="111222333",
        tipo_persona="juridica",
        razon_social_ref="Proveedor Nuevo S.A.S.",
        tipo_relacion="proveedor",
        correo_destino="contacto@proveedor.com",
    )
    assert "creación" in mensaje


def test_generar_invitacion_nit_duplicado_en_maestro():
    nit_existente = next(iter(modulo1.MAESTRO_TERCEROS_DEMO))
    mensaje, _ = modulo1.generar_invitacion(
        nit=nit_existente,
        tipo_persona="juridica",
        razon_social_ref="Ya existe",
        tipo_relacion="proveedor",
        correo_destino="contacto@proveedor.com",
    )
    assert "actualización" in mensaje


def test_generar_invitacion_datos_incompletos():
    mensaje, _ = modulo1.generar_invitacion(
        nit="", tipo_persona="juridica", razon_social_ref="", tipo_relacion="proveedor",
        correo_destino="",
    )
    assert "Faltan datos" in mensaje


def test_construir_payload_tercero_campos_basicos():
    payload = modulo1.construir_payload_tercero(_tramite_minimo())
    assert payload["erp"]["nit"] == "000000000"
    assert payload["erp"]["tipo_persona"] == "juridica"
    assert payload["erp"]["medio_pago"] == "transferencia"
    assert payload["erp"]["certificacion_bancaria"] is None


def test_construir_payload_tercero_sin_camara_de_comercio_no_falla():
    tramite = _tramite_minimo()
    payload = modulo1.construir_payload_tercero(tramite)
    assert payload["compliance"]["situacion_control_grupo_empresarial"] is None
    assert payload["compliance"]["representantes_legales_camara_comercio"] == []
