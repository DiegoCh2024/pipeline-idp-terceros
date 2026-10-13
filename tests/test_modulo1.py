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
                "nit": {"valor": "900150015"},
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
    assert payload["erp"]["nit"] == "900150015"
    assert payload["erp"]["tipo_persona"] == "juridica"
    assert payload["erp"]["medio_pago"] == "transferencia"
    assert payload["erp"]["certificacion_bancaria"] is None


def test_construir_payload_tercero_sin_camara_de_comercio_no_falla():
    tramite = _tramite_minimo()
    payload = modulo1.construir_payload_tercero(tramite)
    assert payload["compliance"]["situacion_control_grupo_empresarial"] is None
    assert payload["compliance"]["representantes_legales_camara_comercio"] == []


# ---------------------------------------------------------------------
# Integración con el repositorio documental (Módulo 6): cada carga exitosa
# debe archivar una copia del PDF original, no solo el dato extraído. Se usa
# monkeypatch sobre extraer_rut/extraer_camara_comercio/extraer_certificacion_bancaria
# y guardar_documento para probar la conexión sin depender de un PDF real.
# ---------------------------------------------------------------------

class _ArchivoFalso:
    def __init__(self, ruta):
        self.name = ruta


def _preparar_repo_falso(monkeypatch, tmp_path):
    llamadas = []

    def _guardar_falso(ruta_base, nit, codigo, tipo, ruta_origen):
        llamadas.append({"ruta_base": ruta_base, "nit": nit, "codigo": codigo, "tipo": tipo, "ruta_origen": ruta_origen})
        # Ruta "del repositorio" realista (no el nombre arbitrario del archivo original) --
        # para poder distinguir en las pruebas si el trámite terminó apuntando a esta ruta o
        # al archivo temporal original.
        return {"valido": True, "ruta": f"{nit}_{tipo}_v1.pdf", "version": 1}

    monkeypatch.setattr(modulo1, "guardar_documento", _guardar_falso)
    monkeypatch.setattr(modulo1, "RUTA_BASE_REPOSITORIO", str(tmp_path / "repo"))
    return llamadas


def test_cargar_rut_archiva_el_documento_original(tmp_path, monkeypatch):
    codigo = "TRM-ARCHIVO-RUT"
    modulo1.TRAMITES[codigo] = {"codigo": codigo, "tipo_persona_esperado": "juridica"}
    monkeypatch.setattr(
        modulo1, "extraer_rut",
        lambda ruta: {"estado": "OK", "tipo_persona": "juridica", "campos": {"nit": {"valor": "900150015"}}},
    )
    llamadas = _preparar_repo_falso(monkeypatch, tmp_path)

    modulo1.cargar_rut(codigo, _ArchivoFalso(str(tmp_path / "original.pdf")))

    assert len(llamadas) == 1
    assert llamadas[0]["nit"] == "900150015"
    assert llamadas[0]["codigo"] == codigo
    assert llamadas[0]["tipo"] == "rut"


def test_cargar_rut_la_trazabilidad_apunta_al_repositorio_no_al_temporal(tmp_path, monkeypatch):
    """
    El renombrado debe ocurrir en el momento de la carga (Módulo 1), no después -- así la
    trazabilidad (ERP, pestaña de revisión manual) nunca termina apuntando a un nombre de
    archivo arbitrario (el temporal que asigna Gradio), siempre al nombre estándar y
    versionado del repositorio.
    """
    codigo = "TRM-ARCHIVO-TRAZA"
    modulo1.TRAMITES[codigo] = {"codigo": codigo, "tipo_persona_esperado": "juridica"}
    monkeypatch.setattr(
        modulo1, "extraer_rut",
        lambda ruta: {"estado": "OK", "tipo_persona": "juridica", "campos": {"nit": {"valor": "900150015"}}},
    )
    _preparar_repo_falso(monkeypatch, tmp_path)
    ruta_temporal = str(tmp_path / "7f3a9c_tmpupload.pdf")

    modulo1.cargar_rut(codigo, _ArchivoFalso(ruta_temporal))

    ruta_final = modulo1.TRAMITES[codigo]["rut_archivo_ruta"]
    assert ruta_final != ruta_temporal
    assert ruta_final == "900150015_rut_v1.pdf"


def test_cargar_rut_sin_nit_mantiene_la_ruta_temporal_como_respaldo(tmp_path, monkeypatch):
    """Si no se pudo identificar el NIT, no hay bajo qué carpeta archivar -- se mantiene la
    ruta temporal como respaldo en vez de perder la referencia al documento por completo."""
    codigo = "TRM-ARCHIVO-SIN-NIT-TRAZA"
    modulo1.TRAMITES[codigo] = {"codigo": codigo, "tipo_persona_esperado": "natural"}
    monkeypatch.setattr(
        modulo1, "extraer_rut",
        lambda ruta: {"estado": "DOCUMENTO_NO_VALIDO", "mensaje_usuario": "no es un RUT", "campos": {}},
    )
    _preparar_repo_falso(monkeypatch, tmp_path)
    ruta_temporal = str(tmp_path / "original.pdf")

    modulo1.cargar_rut(codigo, _ArchivoFalso(ruta_temporal))

    assert modulo1.TRAMITES[codigo]["rut_archivo_ruta"] == ruta_temporal


def test_cargar_rut_sin_nit_no_archiva(tmp_path, monkeypatch):
    codigo = "TRM-ARCHIVO-SIN-NIT"
    modulo1.TRAMITES[codigo] = {"codigo": codigo, "tipo_persona_esperado": "natural"}
    monkeypatch.setattr(
        modulo1, "extraer_rut",
        lambda ruta: {"estado": "DOCUMENTO_NO_VALIDO", "mensaje_usuario": "no es un RUT", "campos": {}},
    )
    llamadas = _preparar_repo_falso(monkeypatch, tmp_path)

    modulo1.cargar_rut(codigo, _ArchivoFalso(str(tmp_path / "original.pdf")))

    assert llamadas == []  # no hay NIT bajo el cual archivar


def test_cargar_camara_comercio_usa_el_nit_del_rut_ya_cargado(tmp_path, monkeypatch):
    codigo = "TRM-ARCHIVO-CC"
    modulo1.TRAMITES[codigo] = {
        "codigo": codigo,
        "rut_resultado": {"campos": {"nit": {"valor": "900150015"}}},
    }
    monkeypatch.setattr(
        modulo1, "extraer_camara_comercio",
        lambda ruta: {"estado": "OK", "campos": {"nit": {"valor": "900150015"}}},
    )
    monkeypatch.setattr(
        modulo1, "cruzar_rut_camara_comercio",
        lambda rut, cc: {"aplica": True, "coincide": True, "nit_rut": "900150015"},
    )
    llamadas = _preparar_repo_falso(monkeypatch, tmp_path)

    modulo1.cargar_camara_comercio(codigo, _ArchivoFalso(str(tmp_path / "original.pdf")))

    assert len(llamadas) == 1
    assert llamadas[0]["nit"] == "900150015"
    assert llamadas[0]["tipo"] == "camara_comercio"
    assert modulo1.TRAMITES[codigo]["cc_archivo_ruta"] == "900150015_camara_comercio_v1.pdf"


def test_cargar_certificacion_bancaria_archiva_el_documento(tmp_path, monkeypatch):
    codigo = "TRM-ARCHIVO-CB"
    modulo1.TRAMITES[codigo] = {
        "codigo": codigo,
        "rut_resultado": {"campos": {"nit": {"valor": "900150015"}, "dv": {"valor": "8"}}},
    }
    monkeypatch.setattr(
        modulo1, "extraer_certificacion_bancaria",
        lambda ruta: {"estado": "OK", "fuente": "nativo", "campos": {
            "numero_identificacion_titular": {"valor": "900150015"},
        }, "advertencias": []},
    )
    llamadas = _preparar_repo_falso(monkeypatch, tmp_path)

    modulo1.cargar_certificacion_bancaria(codigo, _ArchivoFalso(str(tmp_path / "original.pdf")))

    assert len(llamadas) == 1
    assert llamadas[0]["tipo"] == "certificacion_bancaria"
    assert modulo1.TRAMITES[codigo]["cb_archivo_ruta"] == "900150015_certificacion_bancaria_v1.pdf"


# ---------------------------------------------------------------------
# _documentos_no_aptos_para_envio — defensa en profundidad contra un
# documento vencido, incluso si un extractor olvidara fijar estado=RECHAZADO
# (hueco real encontrado con el camino OCR de RUT, ver extraer_rut_ocr).
# ---------------------------------------------------------------------

def test_documento_vencido_bloquea_aunque_estado_no_sea_rechazado():
    tramite = {
        "rut_resultado": {"estado": "OK_OCR", "vigencia": {"vigente": False, "dias_transcurridos": 106, "limite_dias": 90}},
        "cc_resultado": None,
        "cert_bancaria_resultado": None,
    }
    problemas = modulo1._documentos_no_aptos_para_envio(tramite)
    assert len(problemas) == 1
    assert "RUT" in problemas[0]


def test_documento_vigente_no_bloquea():
    tramite = {
        "rut_resultado": {"estado": "OK", "vigencia": {"vigente": True, "dias_transcurridos": 10, "limite_dias": 90}},
        "cc_resultado": None,
        "cert_bancaria_resultado": None,
    }
    assert modulo1._documentos_no_aptos_para_envio(tramite) == []


def test_cerrar_tramite_bloquea_rut_ocr_vencido_de_punta_a_punta():
    codigo = "TRM-OCR-VENCIDO"
    modulo1.TRAMITES[codigo] = {
        "codigo": codigo,
        "rut_resultado": {"estado": "OK_OCR", "vigencia": {"vigente": False, "dias_transcurridos": 106, "limite_dias": 90}},
        "cc_resultado": None,
        "cert_bancaria_resultado": None,
    }
    resultado = modulo1.cerrar_tramite(codigo, "Juan Perez", "Gerente", True)
    assert "error" in resultado
