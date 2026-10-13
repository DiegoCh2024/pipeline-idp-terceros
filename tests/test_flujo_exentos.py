# -*- coding: utf-8 -*-
"""
Pruebas del flujo de gestión interna de proveedores exentos (ficha, sección 1.8).

Todos los documentos son diccionarios sintéticos (ningún PDF ni dato de un proveedor real): los
extractores se reemplazan por funciones falsas que imitan lo que devuelven los reales -- incluida
la política de vigencia, que usa la función real `aplicar_politica_vigencia` -- así se prueba la
conexión entre el flujo del trámite, los extractores y los Módulos 4 y 5 sin depender de un PDF.
"""
import itertools
import json

import pytest

from idp_terceros import camara_comercio, modulo1, modulo4, modulo5, modulo7, rut
from idp_terceros.modulo1 import FLUJO_GESTION_INTERNA, FLUJO_VINCULACION, TRAMITES

NIT_PRUEBA = "900111222"


class _ArchivoFalso:
    def __init__(self, ruta="documento_sintetico.pdf"):
        self.name = ruta


@pytest.fixture(autouse=True)
def _sin_repositorio_real(monkeypatch):
    # cargar_rut/cargar_camara_comercio archivan el PDF en el repositorio documental (Módulo 6);
    # estas pruebas no tienen PDF real, así que se evita tocar el sistema de archivos.
    monkeypatch.setattr(modulo1, "guardar_documento", lambda *a, **k: {"valido": False})


@pytest.fixture
def conn():
    return modulo5.conectar_erp(":memory:")


@pytest.fixture
def politica_revision_obligatoria(monkeypatch):
    # Decisión del usuario: hoy ningún flujo acepta un documento vencido (ambos rechazan). La
    # política REVISION_OBLIGATORIA sigue disponible por configuración; estas pruebas la activan a
    # propósito para verificar que el mecanismo funciona si el negocio decidiera usarlo.
    monkeypatch.setitem(modulo1.POLITICA_VIGENCIA_POR_FLUJO, FLUJO_GESTION_INTERNA, "REVISION_OBLIGATORIA")


# ---------------------------------------------------------------------
# Documentos sintéticos y extractores falsos
# ---------------------------------------------------------------------

def _campo(valor, confianza=0.97, categoria="A"):
    return {"valor": valor, "categoria": categoria, "confianza": confianza}


def _rut_sintetico(tipo="natural", nit=NIT_PRUEBA, vencido=False):
    rut_doc = {
        "estado": "OK", "tipo_persona": tipo, "num_hojas": 4 if tipo == "juridica" else 1,
        "campos": {
            "nit": _campo(nit),
            "razon_social" if tipo == "juridica" else "nombre_completo": _campo("TERCERO DE PRUEBA SAS" if tipo == "juridica" else "PERSONA DE PRUEBA"),
            "ciudad": _campo("Bogotá, D.C.", categoria="B"),
            "telefono_1": _campo("3101234567", categoria="B"),
        },
        "advertencias": [], "responsabilidades": [], "banderas_tributarias": {},
        "vigencia": {"vigente": not vencido, "dias_transcurridos": 120 if vencido else 5, "limite_dias": 90},
    }
    if tipo == "juridica":
        rut_doc.update({"estado_actual": [], "representantes": [], "socios": []})
    return rut_doc


def _extractor_rut(tipo="natural", vencido=False, nit=NIT_PRUEBA):
    def _extraer(ruta, politica_vigencia=rut.POLITICA_VIGENCIA_RECHAZAR):
        resultado = _rut_sintetico(tipo, nit, vencido)
        if vencido:
            rut.aplicar_politica_vigencia(
                resultado, "documento_vencido", "RUT vencido: rechazado.", "RUT vencido: a revisión.",
                politica_vigencia,
            )
        return resultado
    return _extraer


def _extractor_cc(nit=NIT_PRUEBA):
    def _extraer(ruta, **kwargs):
        return {
            "estado": "OK",
            "campos": {"nit": _campo(nit), "razon_social": _campo("TERCERO DE PRUEBA SAS")},
            "representantes": [], "revisores_fiscales": [],
            "vigencia": {"vigente": True, "dias_transcurridos": 3, "limite_dias": 30},
        }
    return _extraer


def _nuevo_tramite(tipo="natural", flujo=FLUJO_GESTION_INTERNA):
    if flujo == FLUJO_GESTION_INTERNA:
        modulo1.generar_invitacion(NIT_PRUEBA, tipo, "Tercero de prueba", "proveedor", None,
                                   flujo=flujo, solicitante="Ana Analista")
    else:
        modulo1.generar_invitacion(NIT_PRUEBA, tipo, "Tercero de prueba", "proveedor",
                                   "contacto@prueba.com", flujo=flujo)
    return list(TRAMITES)[-1]


def _cargar_rut(monkeypatch, codigo, **kwargs):
    monkeypatch.setattr(modulo1, "extraer_rut", _extractor_rut(**kwargs))
    return modulo1.cargar_rut(codigo, _ArchivoFalso())


def _cargar_cc(monkeypatch, codigo, nit=NIT_PRUEBA):
    monkeypatch.setattr(modulo1, "extraer_camara_comercio", _extractor_cc(nit))
    return modulo1.cargar_camara_comercio(codigo, _ArchivoFalso())


def _cerrar_interno(codigo, **kwargs):
    datos = {"autorizacion_declarada": True, "medio_autorizacion": "contrato"}
    datos.update(kwargs)
    return modulo1.cerrar_tramite(codigo, "Ana Analista", "Analista", True, **datos)


# ---------------------------------------------------------------------
# Configuración por flujo (catálogos, no lógica repetida)
# ---------------------------------------------------------------------

def test_gestion_interna_tiene_su_propio_catalogo_de_medios_de_pago():
    interno = [valor for _, valor in modulo1.MEDIOS_PAGO_POR_FLUJO[FLUJO_GESTION_INTERNA]]
    assert interno == ["tarjeta_debito", "tarjeta_credito", "link_pago", "transferencia"]


def test_catalogo_de_vinculacion_no_cambia():
    assert modulo1.MEDIOS_PAGO_POR_FLUJO[FLUJO_VINCULACION] == [
        ("Transferencia bancaria", "transferencia"), ("Tarjeta de crédito", "tarjeta"),
    ]


def test_ningun_flujo_acepta_documentos_vencidos_por_defecto():
    assert modulo1.POLITICA_VIGENCIA_POR_FLUJO[FLUJO_VINCULACION] == "RECHAZAR"
    assert modulo1.POLITICA_VIGENCIA_POR_FLUJO[FLUJO_GESTION_INTERNA] == "RECHAZAR"


def test_gestion_interna_solo_pide_certificacion_bancaria_si_se_pacta_transferencia():
    # La matriz del flujo no la incluye: la certificación bancaria depende del medio de pago.
    for documentos in modulo1.DOCUMENTOS_POR_FLUJO[FLUJO_GESTION_INTERNA].values():
        assert "certificacion_bancaria" not in documentos
    base = {"flujo": FLUJO_GESTION_INTERNA, "tipo_persona_esperado": "natural"}
    assert "certificacion_bancaria" not in modulo1.documentos_exigibles({**base, "medio_pago": "link_pago"})
    assert "certificacion_bancaria" in modulo1.documentos_exigibles({**base, "medio_pago": "transferencia"})


def test_la_regla_de_pago_por_monto_no_tiene_valor_por_defecto():
    for flujo in (FLUJO_VINCULACION, FLUJO_GESTION_INTERNA):
        assert modulo1.REGLA_PAGO_POR_MONTO[flujo]["monto_minimo_transferencia"] is None
        assert modulo1.REGLA_PAGO_POR_MONTO[flujo]["monto_minimo_transferencia_uvt"] is None
        assert modulo1.transferencia_obligatoria_por_monto({"flujo": flujo, "monto_estimado": 10**12}) is False


# ---------------------------------------------------------------------
# Backoffice: tipo de flujo
# ---------------------------------------------------------------------

def test_gestion_interna_no_genera_correo_ni_enlace():
    resumen, correo = modulo1.generar_invitacion(
        NIT_PRUEBA, "natural", "Tercero de prueba", "proveedor", None,
        flujo=FLUJO_GESTION_INTERNA, solicitante="Ana Analista",
    )
    tramite = TRAMITES[list(TRAMITES)[-1]]
    assert correo == ""
    assert tramite["flujo"] == FLUJO_GESTION_INTERNA
    assert tramite["solicitante_interno"] == "Ana Analista"
    assert tramite["correo_destino"] is None and tramite["fecha_expiracion"] is None
    assert "No se genera correo" in resumen


def test_gestion_interna_exige_solicitante():
    resumen, _ = modulo1.generar_invitacion(
        NIT_PRUEBA, "natural", "Tercero de prueba", "proveedor", None, flujo=FLUJO_GESTION_INTERNA,
    )
    assert "Faltan datos" in resumen and "solicitante" in resumen


def test_flujo_desconocido_se_rechaza():
    resumen, _ = modulo1.generar_invitacion(NIT_PRUEBA, "natural", "x", "proveedor", "a@b.co", flujo="OTRO_FLUJO")
    assert "no reconocido" in resumen


def test_tramite_de_vinculacion_conserva_su_comportamiento():
    codigo = _nuevo_tramite(flujo=FLUJO_VINCULACION)
    tramite = TRAMITES[codigo]
    assert tramite["flujo"] == FLUJO_VINCULACION
    assert tramite["correo_destino"] == "contacto@prueba.com" and tramite["fecha_expiracion"] is not None


def test_abrir_tramite_interno_salta_el_consentimiento_del_proveedor():
    codigo = _nuevo_tramite("natural")
    _, info, fase1, fase2, medios, autorizacion = modulo1.abrir_tramite_ui(codigo)
    assert info.startswith("✅")
    assert fase1["visible"] is False and fase2["visible"] is True and autorizacion["visible"] is True
    assert [v for _, v in medios["choices"]] == ["tarjeta_debito", "tarjeta_credito", "link_pago", "transferencia"]


def test_abrir_tramite_de_vinculacion_pide_consentimiento():
    codigo = _nuevo_tramite(flujo=FLUJO_VINCULACION)
    _, _, fase1, fase2, medios, autorizacion = modulo1.abrir_tramite_ui(codigo)
    assert fase1["visible"] is True and fase2["visible"] is False and autorizacion["visible"] is False
    assert [v for _, v in medios["choices"]] == ["transferencia", "tarjeta"]


# ---------------------------------------------------------------------
# Documentos por flujo y medio de pago
# ---------------------------------------------------------------------

def test_persona_natural_gestion_interna_cierra_con_solo_rut_vigente_sin_certificacion_bancaria(monkeypatch):
    codigo = _nuevo_tramite("natural")
    _cargar_rut(monkeypatch, codigo, tipo="natural")
    modulo1.seleccionar_medio_pago(codigo, "tarjeta_debito")

    resultado = _cerrar_interno(codigo)

    assert "error" not in resultado
    assert TRAMITES[codigo]["cert_bancaria_resultado"] is None
    assert resultado["erp"]["certificacion_bancaria"] is None
    assert resultado["metadatos_tramite"]["flujo"] == FLUJO_GESTION_INTERNA


def test_persona_juridica_gestion_interna_sin_camara_de_comercio_no_puede_cerrar(monkeypatch):
    codigo = _nuevo_tramite("juridica")
    _cargar_rut(monkeypatch, codigo, tipo="juridica")

    resultado = _cerrar_interno(codigo)
    assert "error" in resultado and "Cámara de Comercio" in resultado["detalle"]

    _cargar_cc(monkeypatch, codigo)
    assert "error" not in _cerrar_interno(codigo)


def test_cierre_sin_rut_tampoco_es_posible():
    codigo = _nuevo_tramite("natural")
    resultado = _cerrar_interno(codigo)
    assert "error" in resultado and "RUT" in resultado["detalle"]


def test_gestion_interna_rechaza_un_medio_desconocido_y_acepta_link_de_pago(monkeypatch):
    codigo = _nuevo_tramite("natural")
    mensaje, fase5, fase6 = modulo1.seleccionar_medio_pago(codigo, "efectivo")
    assert fase5["visible"] is False and fase6["visible"] is False and "válido" in mensaje
    assert TRAMITES[codigo].get("medio_pago") is None

    mensaje, fase5, fase6 = modulo1.seleccionar_medio_pago(codigo, "link_pago")
    assert fase5["visible"] is False and fase6["visible"] is True
    assert TRAMITES[codigo]["medio_pago"] == "link_pago"


def test_gestion_interna_no_acepta_certificacion_bancaria_si_el_pago_no_es_transferencia():
    codigo = _nuevo_tramite("natural")
    modulo1.seleccionar_medio_pago(codigo, "link_pago")
    mensaje, siguiente = modulo1.cargar_certificacion_bancaria(codigo, _ArchivoFalso())
    assert "no aplica" in mensaje and siguiente["visible"] is False
    assert TRAMITES[codigo].get("cert_bancaria_resultado") is None


def _extractor_cb(nit=NIT_PRUEBA):
    def _extraer(ruta, **kwargs):
        return {
            "estado": "OK", "fuente": "texto", "advertencias": [],
            "campos": {"banco": _campo("BANCO SINTETICO"), "nombre_titular": _campo("PERSONA DE PRUEBA"),
                       "numero_identificacion_titular": _campo(nit), "numero_cuenta": _campo("12345678901")},
            "vigencia": {"vigente": True, "dias_transcurridos": 3, "limite_dias": 30},
        }
    return _extraer


def _cargar_cb(monkeypatch, codigo, nit=NIT_PRUEBA):
    monkeypatch.setattr(modulo1, "extraer_certificacion_bancaria", _extractor_cb(nit))
    return modulo1.cargar_certificacion_bancaria(codigo, _ArchivoFalso())


def test_gestion_interna_con_transferencia_pide_certificacion_bancaria_y_no_cierra_sin_ella(monkeypatch):
    codigo = _nuevo_tramite("natural")
    _cargar_rut(monkeypatch, codigo, tipo="natural")
    mensaje, fase5, fase6 = modulo1.seleccionar_medio_pago(codigo, "transferencia")
    assert fase5["visible"] is True and fase6["visible"] is False and "certificación bancaria" in mensaje
    assert TRAMITES[codigo]["medio_pago"] == "transferencia"

    resultado = _cerrar_interno(codigo)
    assert "error" in resultado and "Certificación bancaria" in resultado["detalle"]

    _cargar_cb(monkeypatch, codigo)
    resultado = _cerrar_interno(codigo)
    assert "error" not in resultado
    assert resultado["erp"]["certificacion_bancaria"] is not None


def test_certificacion_bancaria_de_otro_tercero_se_rechaza_tambien_en_gestion_interna(monkeypatch):
    codigo = _nuevo_tramite("natural")
    _cargar_rut(monkeypatch, codigo, tipo="natural")
    modulo1.seleccionar_medio_pago(codigo, "transferencia")
    mensaje, siguiente = _cargar_cb(monkeypatch, codigo, nit="800150003")
    assert "no coincide" in mensaje and siguiente["visible"] is False


def test_regla_de_pago_por_monto_configurable(monkeypatch):
    monkeypatch.setitem(modulo1.REGLA_PAGO_POR_MONTO, FLUJO_GESTION_INTERNA, {"monto_minimo_transferencia": 5_000_000})

    modulo1.generar_invitacion(NIT_PRUEBA, "natural", "Tercero de prueba", "proveedor", None,
                               flujo=FLUJO_GESTION_INTERNA, solicitante="Ana Analista", monto_estimado=2_000_000)
    bajo = list(TRAMITES)[-1]
    modulo1.generar_invitacion(NIT_PRUEBA, "natural", "Tercero de prueba", "proveedor", None,
                               flujo=FLUJO_GESTION_INTERNA, solicitante="Ana Analista", monto_estimado=5_000_000)
    alto = list(TRAMITES)[-1]
    modulo1.generar_invitacion(NIT_PRUEBA, "natural", "Tercero de prueba", "proveedor", None,
                               flujo=FLUJO_GESTION_INTERNA, solicitante="Ana Analista")
    sin_monto = list(TRAMITES)[-1]

    assert modulo1.transferencia_obligatoria_por_monto(TRAMITES[bajo]) is False
    assert modulo1.transferencia_obligatoria_por_monto(TRAMITES[alto]) is True
    assert modulo1.transferencia_obligatoria_por_monto(TRAMITES[sin_monto]) is False

    # bajo el umbral vale cualquier medio; en el umbral solo transferencia
    assert TRAMITES[bajo].get("medio_pago") is None
    modulo1.seleccionar_medio_pago(bajo, "link_pago")
    assert TRAMITES[bajo]["medio_pago"] == "link_pago"
    mensaje, fase5, fase6 = modulo1.seleccionar_medio_pago(alto, "link_pago")
    assert "monto" in mensaje and fase5["visible"] is False and fase6["visible"] is False
    assert TRAMITES[alto].get("medio_pago") is None
    mensaje, fase5, fase6 = modulo1.seleccionar_medio_pago(alto, "transferencia")
    assert fase5["visible"] is True and TRAMITES[alto]["medio_pago"] == "transferencia"


def test_la_uvt_de_2026_es_la_fijada_por_la_dian():
    # DIAN, Resolución 000238 del 15 de diciembre de 2025: cincuenta y dos mil trescientos setenta y cuatro pesos.
    assert modulo1.valor_uvt(2026) == 52374
    assert "000238" in modulo1.UVT_POR_ANIO[2026]["fuente"]
    assert modulo1.uvt_a_pesos(3500, 2026) == 183_309_000  # umbral de 3.500 UVT del parágrafo 3 del art. 437 ET
    assert modulo1.pesos_a_uvt(52374 * 10, 2026) == pytest.approx(10)


def test_un_anio_sin_uvt_verificada_falla_en_voz_alta():
    with pytest.raises(ValueError, match="2031"):
        modulo1.valor_uvt(2031)


def test_la_regla_de_pago_puede_darse_en_uvt(monkeypatch):
    monkeypatch.setitem(modulo1.REGLA_PAGO_POR_MONTO, FLUJO_GESTION_INTERNA,
                        {"monto_minimo_transferencia": None, "monto_minimo_transferencia_uvt": 100})
    umbral = 100 * 52374  # 5.237.400 pesos con la UVT de 2026
    base = {"flujo": FLUJO_GESTION_INTERNA, "fecha_creacion": modulo1.datetime(2026, 5, 4)}
    assert modulo1.transferencia_obligatoria_por_monto({**base, "monto_estimado": umbral}) is True
    assert modulo1.transferencia_obligatoria_por_monto({**base, "monto_estimado": umbral - 1}) is False
    assert modulo1.transferencia_obligatoria_por_monto({**base, "monto_estimado": None}) is False
    # un trámite de un año sin UVT registrada no se resuelve en silencio
    sin_uvt = {"flujo": FLUJO_GESTION_INTERNA, "fecha_creacion": modulo1.datetime(2031, 1, 2), "monto_estimado": 1}
    with pytest.raises(ValueError, match="2031"):
        modulo1.transferencia_obligatoria_por_monto(sin_uvt)


def test_si_hay_umbral_en_pesos_y_en_uvt_manda_el_de_pesos(monkeypatch):
    monkeypatch.setitem(modulo1.REGLA_PAGO_POR_MONTO, FLUJO_GESTION_INTERNA,
                        {"monto_minimo_transferencia": 1_000_000, "monto_minimo_transferencia_uvt": 100})
    tramite = {"flujo": FLUJO_GESTION_INTERNA, "fecha_creacion": modulo1.datetime(2031, 1, 2), "monto_estimado": 1_000_000}
    assert modulo1.transferencia_obligatoria_por_monto(tramite) is True  # no consulta la UVT de 2031


def test_sin_regla_configurada_el_monto_no_cambia_nada():
    modulo1.generar_invitacion(NIT_PRUEBA, "natural", "Tercero de prueba", "proveedor", None,
                               flujo=FLUJO_GESTION_INTERNA, solicitante="Ana Analista", monto_estimado=10**10)
    codigo = list(TRAMITES)[-1]
    modulo1.seleccionar_medio_pago(codigo, "tarjeta_debito")
    assert TRAMITES[codigo]["medio_pago"] == "tarjeta_debito"


@pytest.mark.parametrize("monto", [-1, "mucho", True])
def test_monto_estimado_invalido_se_rechaza(monto):
    resumen, correo = modulo1.generar_invitacion(
        NIT_PRUEBA, "natural", "Tercero de prueba", "proveedor", None,
        flujo=FLUJO_GESTION_INTERNA, solicitante="Ana Analista", monto_estimado=monto,
    )
    assert "valor estimado" in resumen and correo == ""


def test_camara_de_comercio_de_persona_natural_en_gestion_interna_se_ignora(monkeypatch):
    codigo = _nuevo_tramite("natural")
    _cargar_rut(monkeypatch, codigo, tipo="natural")
    mensaje, siguiente = _cargar_cc(monkeypatch, codigo)
    assert "no aplica" in mensaje and siguiente["visible"] is True
    assert TRAMITES[codigo].get("cc_resultado") is None


# ---------------------------------------------------------------------
# Política de vigencia por flujo
# ---------------------------------------------------------------------

def test_rut_vencido_en_gestion_interna_se_rechaza_igual_que_en_vinculacion(monkeypatch):
    codigo = _nuevo_tramite("natural")
    mensaje, siguiente = _cargar_rut(monkeypatch, codigo, tipo="natural", vencido=True)

    assert siguiente["visible"] is False and "RUT vencido" in mensaje
    assert TRAMITES[codigo]["rut_resultado"]["estado"] == "RECHAZADO"
    assert "error" in _cerrar_interno(codigo)


def test_camara_de_comercio_vencida_en_gestion_interna_se_rechaza(monkeypatch):
    codigo = _nuevo_tramite("juridica")
    _cargar_rut(monkeypatch, codigo, tipo="juridica")

    def _cc_vencida(ruta, politica_vigencia=rut.POLITICA_VIGENCIA_RECHAZAR):
        resultado = _extractor_cc()(ruta)
        resultado["vigencia"] = {"vigente": False, "dias_transcurridos": 45, "limite_dias": 30}
        rut.aplicar_politica_vigencia(resultado, "vigencia_o_renovacion_no_cumple", "CC vencida: rechazada.",
                                      "CC vencida: a revisión.", politica_vigencia)
        return resultado

    monkeypatch.setattr(modulo1, "extraer_camara_comercio", _cc_vencida)
    mensaje, siguiente = modulo1.cargar_camara_comercio(codigo, _ArchivoFalso())

    assert siguiente["visible"] is False and mensaje.startswith("❌")
    resultado = _cerrar_interno(codigo)
    assert "error" in resultado and any("Cámara de Comercio" in d for d in resultado["detalle"])


def test_con_politica_de_revision_obligatoria_el_rut_vencido_no_se_rechaza_y_queda_en_revision(monkeypatch, politica_revision_obligatoria):
    codigo = _nuevo_tramite("natural")
    _, siguiente = _cargar_rut(monkeypatch, codigo, tipo="natural", vencido=True)
    resultado_rut = TRAMITES[codigo]["rut_resultado"]

    assert siguiente["visible"] is True                       # el trámite avanza
    assert resultado_rut["estado"] != "RECHAZADO"
    assert resultado_rut["revision_humana_obligatoria"] is True
    assert "DOC_VENCIDO" in resultado_rut["tipificaciones_sugeridas"]
    assert resultado_rut["campos"]["nit"]["valor"] == NIT_PRUEBA  # los datos se conservan

    modulo1.seleccionar_medio_pago(codigo, "link_pago")
    cierre = _cerrar_interno(codigo)
    assert "error" not in cierre
    assert cierre["metadatos_tramite"]["revision_humana_obligatoria"] is True
    assert TRAMITES[codigo]["revision_humana_obligatoria"] is True


def test_rut_vencido_en_vinculacion_se_sigue_rechazando(monkeypatch):
    codigo = _nuevo_tramite("natural", flujo=FLUJO_VINCULACION)
    mensaje, siguiente = _cargar_rut(monkeypatch, codigo, tipo="natural", vencido=True)

    assert siguiente["visible"] is False
    assert TRAMITES[codigo]["rut_resultado"]["estado"] == "RECHAZADO"
    assert "RUT vencido" in mensaje
    resultado = modulo1.cerrar_tramite(codigo, "Proveedor", "Gerente", True)
    assert "error" in resultado


def test_politica_se_pasa_al_extractor_solo_cuando_no_es_la_de_por_defecto(monkeypatch, politica_revision_obligatoria):
    recibidos = []

    def _extractor(ruta, **kwargs):
        recibidos.append(kwargs)
        return _rut_sintetico("natural")

    monkeypatch.setattr(modulo1, "extraer_rut", _extractor)
    modulo1.cargar_rut(_nuevo_tramite("natural", flujo=FLUJO_VINCULACION), _ArchivoFalso())
    modulo1.cargar_rut(_nuevo_tramite("natural"), _ArchivoFalso())
    assert recibidos == [{}, {"politica_vigencia": "REVISION_OBLIGATORIA"}]


def test_aplicar_politica_vigencia_rechazar_y_revision():
    rechazado = {"estado": "OK", "advertencias": []}
    assert rut.aplicar_politica_vigencia(rechazado, "documento_vencido", "msg", "adv", "RECHAZAR") is True
    assert rechazado["estado"] == "RECHAZADO" and rechazado["motivo_bloqueo"] == "documento_vencido"

    en_revision = {"estado": "OK", "advertencias": []}
    assert rut.aplicar_politica_vigencia(en_revision, "documento_vencido", "msg", "adv", "REVISION_OBLIGATORIA") is False
    assert en_revision["estado"] == "OK" and en_revision["revision_humana_obligatoria"] is True
    assert en_revision["tipificaciones_sugeridas"] == ["DOC_VENCIDO"] and en_revision["advertencias"] == ["adv"]


def test_extractor_real_de_camara_de_comercio_respeta_la_politica(monkeypatch):
    """Cámara de Comercio vencida: rechazo en vinculación, revisión obligatoria en gestión interna."""
    import pdfplumber

    class _Pagina:
        def extract_text(self):
            return "Cámara de Comercio de Bogotá. " * 12

    class _Pdf:
        pages = [_Pagina()]

        def __enter__(self):
            return self

        def __exit__(self, *_):
            return False

    monkeypatch.setattr(pdfplumber, "open", lambda ruta: _Pdf())
    monkeypatch.setattr(camara_comercio, "parsear_camara_comercio", lambda texto: {
        "campos": {}, "advertencias": [], "representantes": [], "revisores_fiscales": [],
        "vigencia": {"vigente": False, "dias_transcurridos": 45, "limite_dias": 30},
        "ultimo_ano_renovado_vigente": {"al_dia": False, "motivo": "Renovación atrasada."},
    })

    rechazado = camara_comercio.extraer_camara_comercio("falso.pdf")
    assert rechazado["estado"] == "RECHAZADO"

    en_revision = camara_comercio.extraer_camara_comercio("falso.pdf", politica_vigencia="REVISION_OBLIGATORIA")
    assert en_revision["estado"] == "OK"
    assert en_revision["revision_humana_obligatoria"] is True
    assert "DOC_VENCIDO" in en_revision["tipificaciones_sugeridas"]
    assert "Renovación atrasada." in en_revision["advertencias"][-1]


# ---------------------------------------------------------------------
# Reglas que NO se relajan en gestión interna
# ---------------------------------------------------------------------

def test_camara_de_comercio_con_nit_distinto_al_rut_se_rechaza_en_gestion_interna(monkeypatch):
    codigo = _nuevo_tramite("juridica")
    _cargar_rut(monkeypatch, codigo, tipo="juridica")
    mensaje, siguiente = _cargar_cc(monkeypatch, codigo, nit="800999888")

    assert siguiente["visible"] is False and mensaje.startswith("❌")
    # defensa en profundidad: aunque se invoque el cierre directamente, no se puede cerrar
    resultado = _cerrar_interno(codigo)
    assert "error" in resultado and any("NIT no coincide" in d for d in resultado["detalle"])


def test_pdf_protegido_con_contrasena_sigue_bloqueado_en_gestion_interna(monkeypatch):
    codigo = _nuevo_tramite("natural")
    monkeypatch.setattr(modulo1, "extraer_rut", lambda ruta, **kw: {
        "estado": "BLOQUEADO", "mensaje_usuario": "El archivo PDF está protegido con contraseña.", "campos": {},
    })
    mensaje, siguiente = modulo1.cargar_rut(codigo, _ArchivoFalso())
    assert siguiente["visible"] is False and "contraseña" in mensaje


def test_documento_extranjero_sigue_rechazado_en_gestion_interna(monkeypatch):
    codigo = _nuevo_tramite("natural")
    monkeypatch.setattr(modulo1, "extraer_rut", lambda ruta, **kw: {
        "estado": "PAIS_NO_SOPORTADO", "mensaje_usuario": "Este documento menciona a México.", "campos": {},
    })
    mensaje, siguiente = modulo1.cargar_rut(codigo, _ArchivoFalso())
    assert siguiente["visible"] is False and "México" in mensaje


# ---------------------------------------------------------------------
# Declaración de autorización de datos (Ley 1581)
# ---------------------------------------------------------------------

def _tramite_interno_listo(monkeypatch):
    codigo = _nuevo_tramite("natural")
    _cargar_rut(monkeypatch, codigo, tipo="natural")
    modulo1.seleccionar_medio_pago(codigo, "tarjeta_credito")
    return codigo


def test_cierre_de_gestion_interna_sin_declaracion_de_autorizacion_no_permite_cerrar(monkeypatch):
    codigo = _tramite_interno_listo(monkeypatch)
    sin_declarar = modulo1.cerrar_tramite(codigo, "Ana Analista", "Analista", True)
    assert "error" in sin_declarar and "autorización" in sin_declarar["error"]
    assert TRAMITES[codigo].get("cierre") is None


def test_declaracion_incompleta_no_permite_cerrar(monkeypatch):
    codigo = _tramite_interno_listo(monkeypatch)
    sin_medio = _cerrar_interno(codigo, medio_autorizacion=None)
    assert "error" in sin_medio and "medio" in sin_medio["error"]
    otro_sin_texto = _cerrar_interno(codigo, medio_autorizacion="otro", medio_autorizacion_otro="  ")
    assert "error" in otro_sin_texto and "especificarlo" in otro_sin_texto["error"]
    medio_inventado = _cerrar_interno(codigo, medio_autorizacion="verbal")
    assert "error" in medio_inventado


def test_declaracion_valida_queda_en_los_metadatos_y_no_en_los_datos_del_tercero(monkeypatch):
    codigo = _tramite_interno_listo(monkeypatch)
    resultado = _cerrar_interno(codigo, medio_autorizacion="otro", medio_autorizacion_otro="Correo del titular")

    autorizacion = resultado["metadatos_tramite"]["autorizacion_datos"]
    assert autorizacion["declarada"] is True and autorizacion["medio"] == "otro"
    assert autorizacion["medio_otro"] == "Correo del titular" and autorizacion["declarado_por"] == "Ana Analista"
    assert "autorizacion_datos" not in resultado["erp"]  # no es un dato del tercero


def test_vinculacion_no_exige_la_declaracion_de_autorizacion(monkeypatch):
    codigo = _nuevo_tramite("natural", flujo=FLUJO_VINCULACION)
    _cargar_rut(monkeypatch, codigo, tipo="natural")
    resultado = modulo1.cerrar_tramite(codigo, "Proveedor", "Gerente", True)
    assert "error" not in resultado and resultado["metadatos_tramite"]["autorizacion_datos"] is None


def test_autorizacion_queda_en_la_trazabilidad_del_modulo_5(conn):
    payload_erp = {"nit": NIT_PRUEBA, "tipo_persona": "natural", "razon_social_o_nombre": "PERSONA DE PRUEBA"}
    autorizacion = {"declarada": True, "medio": "contrato", "medio_descripcion": "Contrato", "timestamp": "2026-10-02"}

    modulo5.registrar_en_erp(conn, payload_erp, "TRM-A", metadatos={"autorizacion_datos": autorizacion})
    filas = conn.execute("SELECT * FROM auditoria WHERE campo = 'autorizacion_datos'").fetchall()
    assert len(filas) == 1 and filas[0]["tipo_evento"] == "autorizacion_datos"
    assert json.loads(filas[0]["valor_nuevo"])["medio"] == "contrato"

    modulo5.registrar_en_erp(conn, dict(payload_erp, nit="800111333"), "TRM-B")  # sin metadatos: no cambia nada
    assert conn.execute("SELECT COUNT(*) FROM auditoria WHERE campo = 'autorizacion_datos'").fetchone()[0] == 1


# ---------------------------------------------------------------------
# Score (Módulo 4) y enrutamiento
# ---------------------------------------------------------------------

def test_completitud_de_gestion_interna_no_penaliza_lo_que_el_flujo_no_pide():
    natural = _rut_sintetico("natural")
    juridica = _rut_sintetico("juridica")
    cc = {"estado": "OK"}

    assert modulo4.completitud_documental(natural, None, None, "link_pago", flujo=FLUJO_GESTION_INTERNA) == 1.0
    assert modulo4.completitud_documental(juridica, cc, None, "link_pago", flujo=FLUJO_GESTION_INTERNA) == 1.0
    assert modulo4.completitud_documental(juridica, None, None, "link_pago", flujo=FLUJO_GESTION_INTERNA) < 1.0
    # con transferencia, la certificación bancaria sí cuenta en gestión interna
    cb = {"estado": "OK"}
    assert modulo4.completitud_documental(natural, None, cb, "transferencia", flujo=FLUJO_GESTION_INTERNA) == 1.0
    assert modulo4.completitud_documental(natural, None, None, "transferencia", flujo=FLUJO_GESTION_INTERNA) < 1.0
    # en vinculación, la natural sin Cámara de Comercio sigue pesando un poco (comportamiento original)
    assert modulo4.completitud_documental(natural, None, None, "tarjeta") < 1.0


def test_decidir_enrutamiento_con_revision_obligatoria_nunca_aprueba_automatico():
    sin_motivos = modulo4.decidir_enrutamiento(99.0, {"coincidencia": False})
    con_motivos = modulo4.decidir_enrutamiento(99.0, {"coincidencia": False}, ["RUT: documento vencido"])
    assert sin_motivos["decision"] == "aprobacion_automatica"
    assert con_motivos["decision"] == "revision_humana" and con_motivos["revision_humana_obligatoria"] is True
    assert "RUT: documento vencido" in con_motivos["motivo"]


def test_con_revision_obligatoria_un_documento_vencido_nunca_obtiene_aprobacion_automatica_aunque_el_score_supere_95(monkeypatch, conn, politica_revision_obligatoria):
    monkeypatch.setattr(modulo7, "_conexion_erp_hilo", lambda: conn)
    # Esta prueba trata de otra regla: se relaja la condición de los paquetes para que el score decida solo.
    monkeypatch.setattr(modulo4, "ESTADOS_PAQUETE_QUE_PERMITEN_APROBACION_AUTOMATICA", ("LISTO", "LISTO_CON_ALERTAS"))

    # Control: el mismo trámite con el RUT vigente SÍ supera el 95 % y se aprueba solo.
    vigente = _tramite_interno_listo(monkeypatch)
    resultado_vigente = modulo7.procesar_cierre_completo(
        vigente, "Ana Analista", "Analista", True, True, "contrato", None,
    )
    assert resultado_vigente["revision"]["score_extraccion"]["score"] >= 95
    assert resultado_vigente["revision"]["decision"] == "aprobacion_automatica"

    # Mismo score, pero con el RUT vencido que la política dejó pasar: va a revisión obligatoria.
    codigo = _nuevo_tramite("natural")
    _cargar_rut(monkeypatch, codigo, tipo="natural", vencido=True)
    modulo1.seleccionar_medio_pago(codigo, "tarjeta_credito")
    resultado = modulo7.procesar_cierre_completo(codigo, "Ana Analista", "Analista", True, True, "contrato", None)

    assert resultado["revision"]["score_extraccion"]["score"] >= 95
    assert resultado["revision"]["decision"] == "revision_humana"
    assert TRAMITES[codigo]["estado"] == "pendiente_revision_humana"
    assert TRAMITES[codigo]["resultado_modulo4"]["enrutamiento"]["revision_humana_obligatoria"] is True


def test_exencion_de_camara_de_comercio_declarada_tambien_fuerza_revision_obligatoria():
    tramite = {"cc_exencion": {"declarada": True, "revision_humana_obligatoria": True}}
    assert any("exención" in m for m in modulo1.motivos_revision_obligatoria(tramite))
    assert modulo1.motivos_revision_obligatoria({}) == []


def test_con_revision_obligatoria_el_documento_vencido_queda_tipificado(monkeypatch, politica_revision_obligatoria):
    codigo = _nuevo_tramite("natural")
    _cargar_rut(monkeypatch, codigo, tipo="natural", vencido=True)
    sugerencias = modulo7.sugerir_tipificaciones(TRAMITES[codigo])
    assert [s["tipificacion"] for s in sugerencias] == ["DOC_VENCIDO"]
    assert modulo7.sugerir_tipificaciones(TRAMITES[_nuevo_tramite("natural")]) == []


# ---------------------------------------------------------------------
# Medición de tiempo para el OE4
# ---------------------------------------------------------------------

def test_se_registra_la_marca_de_tiempo_del_primer_documento_y_de_la_decision_final(monkeypatch, conn):
    monkeypatch.setattr(modulo7, "_conexion_erp_hilo", lambda: conn)
    # Esta prueba trata de otra regla: se relaja la condición de los paquetes para que el score decida solo.
    monkeypatch.setattr(modulo4, "ESTADOS_PAQUETE_QUE_PERMITEN_APROBACION_AUTOMATICA", ("LISTO", "LISTO_CON_ALERTAS"))
    codigo = _tramite_interno_listo(monkeypatch)
    assert TRAMITES[codigo]["t_primer_documento"] is not None
    assert modulo1.duracion_tramite_segundos(TRAMITES[codigo]) is None  # aún sin decisión

    resultado = modulo7.procesar_cierre_completo(codigo, "Ana Analista", "Analista", True, True, "contrato", None)

    assert TRAMITES[codigo]["t_decision_final"] >= TRAMITES[codigo]["t_primer_documento"]
    assert modulo1.duracion_tramite_segundos(TRAMITES[codigo]) >= 0
    assert resultado["metadatos_tramite"]["duracion_segundos"] is not None


def test_la_decision_manual_tambien_marca_el_tiempo_y_guarda_la_autorizacion(monkeypatch, conn, politica_revision_obligatoria):
    codigo = _nuevo_tramite("natural")
    _cargar_rut(monkeypatch, codigo, tipo="natural", vencido=True)
    modulo1.seleccionar_medio_pago(codigo, "link_pago")
    _cerrar_interno(codigo)
    TRAMITES[codigo].update({"reporte_cruce": {"discrepancias_para_revision": []}, "estado": "pendiente_revision_humana"})

    decision = modulo7.decidir_revision_manual(conn, codigo, "aprobado", [], "", "Revisor Prueba")

    assert decision["registrado_en_erp"] is True
    assert modulo1.duracion_tramite_segundos(TRAMITES[codigo]) is not None
    assert conn.execute("SELECT COUNT(*) FROM auditoria WHERE campo = 'autorizacion_datos'").fetchone()[0] == 1
