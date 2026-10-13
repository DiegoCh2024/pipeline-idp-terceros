# -*- coding: utf-8 -*-
# ARCHIVO GENERADO — no editar a mano.
# Fuente: Modulo2_Extraccion_RUT.ipynb (celdas 130)
# Regenerar con: python scripts/build_src_from_notebook.py

from .parametros import PARAMETROS
from .modulo1 import (
    tipo_persona_del_tramite, hallazgos_tributarios, interpretar_ica_bogota,
    ACCION_TRIBUTARIA_POR_SEVERIDAD, ACCION_REVISION, ACCION_RECHAZAR,
)
from .modulo3 import (
    consolidar_representantes, consolidar_socios, normalizar_texto_comparacion, comparar_titular_cuenta_bancaria,
)
from .rut import calcular_dv_nit, validar_tipo_documento

# =====================================================================
# PAQUETES DE SALIDA — listas restrictivas y ERP
# =====================================================================
# El prototipo no consulta listas ni carga el ERP: entrega paquetes estructurados que otro sistema consume.
# Principios (calidad antes que velocidad: una omisión genera reproceso):
#   1. Ninguna omisión silenciosa: cada paquete declara su cobertura (qué fuentes se leyeron, qué faltó y qué
#      el prototipo no extrae) y sus alertas.
#   2. Un contrato de datos (JSON Schema) y un estado: LISTO, LISTO_CON_ALERTAS o NO_LISTO. Un paquete que no
#      cumple su esquema nunca sale como listo.
#   3. Una lista única de personas relacionadas, con documento obligatorio, origen y estado de revisión.
# La severidad de cada alerta es configuración (SEVERIDAD_ALERTAS_PAQUETE), no lógica fija (principio 0.2).
import hashlib
import json
import re
from datetime import datetime

VERSION_ESQUEMA_PAQUETES = "1.0"
ESTADO_LISTO = "LISTO"
ESTADO_LISTO_CON_ALERTAS = "LISTO_CON_ALERTAS"
ESTADO_NO_LISTO = "NO_LISTO"
SEV_PAQ_BLOQUEO = "BLOQUEO"   # el paquete no se puede consumir tal cual: NO_LISTO
SEV_PAQ_ALERTA = "ALERTA"     # se puede consumir, pero alguien debe mirar: LISTO_CON_ALERTAS
UMBRAL_CONFIANZA_PERSONA = PARAMETROS["paquetes"]["umbral_confianza_persona"]  # una persona o un campo crítico leído con menos confianza se revisa

SEVERIDAD_ALERTAS_PAQUETE = {
    # Tercero
    "TERCERO_SIN_NIT": SEV_PAQ_BLOQUEO,
    "NIT_DV_NO_COINCIDE": SEV_PAQ_BLOQUEO,
    "TERCERO_SIN_NOMBRE": SEV_PAQ_BLOQUEO,
    "TIPO_PERSONA_DESCONOCIDO": SEV_PAQ_BLOQUEO,
    # Personas relacionadas (paquete para listas): un error aquí puede ocultar un reporte en listas
    "SIN_REPRESENTANTES": SEV_PAQ_BLOQUEO,
    "PERSONA_SIN_NOMBRE": SEV_PAQ_BLOQUEO,
    "PERSONA_SIN_IDENTIFICACION": SEV_PAQ_BLOQUEO,
    "IDENTIFICACION_NO_VERIFICABLE": SEV_PAQ_BLOQUEO,
    "TIPO_DOCUMENTO_NO_VALIDO": SEV_PAQ_BLOQUEO,
    "CONFLICTO_IDENTIFICACION": SEV_PAQ_BLOQUEO,
    "PERSONA_EN_UNA_SOLA_FUENTE": SEV_PAQ_ALERTA,
    "CONFIANZA_BAJA": SEV_PAQ_ALERTA,
    "TABLA_REPRESENTANTES_NO_LEIDA": SEV_PAQ_ALERTA,
    "RUT_SIN_HOJA_REPRESENTANTES": SEV_PAQ_ALERTA,
    "RUT_SIN_HOJA_SOCIOS": SEV_PAQ_ALERTA,
    "PARTICIPACION_SUPERA_100": SEV_PAQ_ALERTA,
    "PARTICIPACION_INCOMPLETA": SEV_PAQ_ALERTA,
    "NOMBRE_DISTINTO_ENTRE_FUENTES": SEV_PAQ_ALERTA,
    # Paquete para el ERP
    "CAMPO_AUSENTE": SEV_PAQ_ALERTA,
    "CAMPO_CRITICO_CONFIANZA_BAJA": SEV_PAQ_ALERTA,
    "TRANSFERENCIA_SIN_CUENTA": SEV_PAQ_BLOQUEO,
    "REGLA_TRIBUTARIA_BLOQUEO": SEV_PAQ_BLOQUEO,
    "REGLA_TRIBUTARIA_ALERTA": SEV_PAQ_ALERTA,
    "TITULAR_CUENTA_IDENTIFICACION_DISTINTA": SEV_PAQ_BLOQUEO,
    "TITULAR_CUENTA_NOMBRE_DISTINTO": SEV_PAQ_ALERTA,
    "TITULAR_CUENTA_NO_VERIFICABLE": SEV_PAQ_ALERTA,
}

# Lo que el prototipo NO extrae: se declara en cada paquete para que nadie lo dé por cubierto.
NO_EXTRAIDO_POR_EL_PROTOTIPO = (
    "beneficiarios_finales",
    "diferenciacion_entre_socios_y_miembros_de_junta_directiva (el RUT, hoja 4, los reúne)",
)

RELACIONES_PERSONA = (
    "representante_legal", "representante_legal_suplente", "socio_o_miembro_de_junta_directiva",
)

ESTADOS_REVISION_PERSONA = ("VERIFICADA_ENTRE_FUENTES", "UNA_FUENTE", "REQUIERE_REVISION")


# ---------------------------------------------------------------------
# Contratos de datos (JSON Schema, borrador 2020-12)
# ---------------------------------------------------------------------
_ESQUEMA_ALERTA = {
    "type": "object",
    "required": ["codigo", "severidad", "mensaje"],
    "properties": {
        "codigo": {"type": "string", "minLength": 1},
        "severidad": {"enum": [SEV_PAQ_BLOQUEO, SEV_PAQ_ALERTA]},
        "mensaje": {"type": "string", "minLength": 1},
        "id_persona": {"type": ["string", "null"]},
    },
    "additionalProperties": False,
}
_ESQUEMA_ESTADO = {"enum": [ESTADO_LISTO, ESTADO_LISTO_CON_ALERTAS, ESTADO_NO_LISTO]}
_PATRON_FECHA_HORA = r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}$"

ESQUEMA_PAQUETE_LISTAS = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "title": "Paquete para la consulta en listas restrictivas",
    "description": "Datos del tercero y lista única de personas relacionadas, listos para consultar en listas "
                   "restrictivas. El resultado de la consulta lo diligencia el sistema receptor.",
    "type": "object",
    "required": ["version_esquema", "tipo_paquete", "codigo_tramite", "version_paquete", "generado_en",
                 "huella_sha256", "tercero", "personas_relacionadas", "cobertura", "estado", "alertas",
                 "resultado_consulta_listas"],
    "properties": {
        "version_esquema": {"const": VERSION_ESQUEMA_PAQUETES},
        "tipo_paquete": {"const": "listas_restrictivas"},
        "codigo_tramite": {"type": "string", "minLength": 1},
        "version_paquete": {"type": "integer", "minimum": 1},
        "generado_en": {"type": "string", "pattern": _PATRON_FECHA_HORA},
        "huella_sha256": {"type": "string", "pattern": "^[0-9a-f]{64}$"},
        "tercero": {
            "type": "object",
            "required": ["nit", "dv", "tipo_persona", "razon_social_o_nombre"],
            "properties": {
                "nit": {"type": ["string", "null"], "pattern": "^[0-9]{3,15}$"},
                "dv": {"type": ["string", "null"], "pattern": "^[0-9]$"},
                "tipo_persona": {"enum": ["natural", "juridica", None]},
                "razon_social_o_nombre": {"type": ["string", "null"]},
            },
            "additionalProperties": False,
        },
        "personas_relacionadas": {
            "type": "array",
            "items": {
                "type": "object",
                "required": ["id_persona", "relaciones", "nombre", "tipo_documento_codigo",
                             "numero_identificacion", "fuentes", "estado_revision", "alertas"],
                "properties": {
                    "id_persona": {"type": "string", "pattern": "^P[0-9]{2,}$"},
                    "relaciones": {"type": "array", "minItems": 1, "items": {"enum": list(RELACIONES_PERSONA)}},
                    "nombre": {"type": ["string", "null"]},
                    "tipo_documento_codigo": {"type": ["string", "null"]},
                    "numero_identificacion": {"type": ["string", "null"], "pattern": "^[0-9]+$"},
                    "dv": {"type": ["string", "null"]},
                    "identificacion_cruda": {"type": ["string", "null"]},
                    "participacion_porcentaje": {"type": ["number", "null"], "minimum": 0},
                    "nacionalidad": {"type": ["string", "null"]},
                    "fuentes": {"type": "array", "minItems": 1, "items": {"enum": ["rut", "camara_comercio"]}},
                    "confianza": {"type": ["number", "null"], "minimum": 0, "maximum": 1},
                    "estado_revision": {"enum": list(ESTADOS_REVISION_PERSONA)},
                    "alertas": {"type": "array", "items": {"type": "string"}},
                },
                "additionalProperties": False,
            },
        },
        "cobertura": {
            "type": "object",
            "required": ["fuentes_leidas", "fuentes_faltantes", "personas_halladas", "personas_a_revisar",
                         "completitud_personas", "no_extraido_por_el_prototipo"],
            "properties": {
                "fuentes_leidas": {"type": "array", "items": {"type": "string"}},
                "fuentes_faltantes": {"type": "array", "items": {"type": "string"}},
                "rut": {"type": ["object", "null"]},
                "personas_por_fuente": {"type": "object"},
                "personas_halladas": {"type": "integer", "minimum": 0},
                "personas_a_revisar": {"type": "integer", "minimum": 0},
                "completitud_personas": {"type": ["number", "null"], "minimum": 0, "maximum": 1},
                "no_extraido_por_el_prototipo": {"type": "array", "items": {"type": "string"}},
            },
            "additionalProperties": False,
        },
        "estado": _ESQUEMA_ESTADO,
        "alertas": {"type": "array", "items": _ESQUEMA_ALERTA},
        "resultado_consulta_listas": {"type": "null"},
        "errores_esquema": {"type": "array", "items": {"type": "string"}},
    },
    # Un paquete que sale como listo exige tercero y personas consultables: es la última defensa contra una omisión.
    "if": {"properties": {"estado": {"enum": [ESTADO_LISTO, ESTADO_LISTO_CON_ALERTAS]}}, "required": ["estado"]},
    "then": {
        "properties": {
            "tercero": {"required": ["nit", "razon_social_o_nombre"],
                        "properties": {"nit": {"type": "string"}, "razon_social_o_nombre": {"type": "string", "minLength": 1}}},
            "personas_relacionadas": {"items": {
                "properties": {"numero_identificacion": {"type": "string"},
                               "tipo_documento_codigo": {"type": "string", "minLength": 1},
                               "nombre": {"type": "string", "minLength": 1}}}},
        }
    },
    "additionalProperties": False,
}

_ESQUEMA_ORIGEN_CAMPO = {
    "type": "object",
    "required": ["origen"],
    "properties": {
        "origen": {"enum": ["extraido", "interpretado", "manual", "ausente"]},
        "documento": {"type": ["string", "null"]},
        "confianza": {"type": ["number", "null"]},
    },
    "additionalProperties": False,
}

ESQUEMA_PAQUETE_ERP = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "title": "Paquete para la actualización del ERP",
    "description": "Datos del tercero, responsabilidades tributarias, medio de pago y origen de cada campo, "
                   "listos para cargar en el maestro de terceros.",
    "type": "object",
    "required": ["version_esquema", "tipo_paquete", "codigo_tramite", "version_paquete", "generado_en",
                 "huella_sha256", "tercero", "tributario", "pago", "origen_de_campos", "cobertura", "estado",
                 "alertas"],
    "properties": {
        "version_esquema": {"const": VERSION_ESQUEMA_PAQUETES},
        "tipo_paquete": {"const": "erp"},
        "codigo_tramite": {"type": "string", "minLength": 1},
        "version_paquete": {"type": "integer", "minimum": 1},
        "generado_en": {"type": "string", "pattern": _PATRON_FECHA_HORA},
        "huella_sha256": {"type": "string", "pattern": "^[0-9a-f]{64}$"},
        "tercero": {
            "type": "object",
            "required": ["nit", "dv", "tipo_persona", "razon_social_o_nombre"],
            "properties": {
                "nit": {"type": ["string", "null"], "pattern": "^[0-9]{3,15}$"},
                "dv": {"type": ["string", "null"], "pattern": "^[0-9]$"},
                "tipo_persona": {"enum": ["natural", "juridica", None]},
                "razon_social_o_nombre": {"type": ["string", "null"]},
                "direccion": {"type": ["string", "null"]},
                "ciudad": {"type": ["string", "null"]},
                "correo_electronico": {"type": ["string", "null"]},
                "telefono": {"type": ["string", "null"]},
                "actividad_economica_principal_ciiu": {"type": ["string", "null"]},
                "tamano_empresa": {"type": ["string", "null"]},
            },
            "additionalProperties": False,
        },
        "tributario": {
            "type": "object",
            "required": ["responsabilidades", "hallazgos_matriz", "ica"],
            "properties": {
                "responsabilidades": {"type": "array", "items": {"type": "string", "pattern": "^[0-9]{2}$"}},
                "banderas_tributarias": {"type": "object"},
                "hallazgos_matriz": {"type": "array", "items": {"type": "object"}},
                "ica": {"type": ["object", "null"]},
            },
            "additionalProperties": False,
        },
        "pago": {
            "type": "object",
            "required": ["medio_pago", "certificacion_bancaria"],
            "properties": {
                "medio_pago": {"type": ["string", "null"]},
                "certificacion_bancaria": {
                    "type": ["object", "null"],
                    "properties": {
                        "banco": {"type": ["string", "null"]},
                        "tipo_cuenta": {"type": ["string", "null"]},
                        "numero_cuenta": {"type": ["string", "null"]},
                        "nombre_titular": {"type": ["string", "null"]},
                    },
                    "additionalProperties": False,
                },
            },
            "additionalProperties": False,
        },
        "origen_de_campos": {"type": "object", "additionalProperties": _ESQUEMA_ORIGEN_CAMPO},
        "cobertura": {
            "type": "object",
            "required": ["fuentes_leidas", "fuentes_faltantes", "campos_ausentes"],
            "properties": {
                "fuentes_leidas": {"type": "array", "items": {"type": "string"}},
                "fuentes_faltantes": {"type": "array", "items": {"type": "string"}},
                "campos_ausentes": {"type": "array", "items": {"type": "string"}},
            },
            "additionalProperties": False,
        },
        "estado": _ESQUEMA_ESTADO,
        "alertas": {"type": "array", "items": _ESQUEMA_ALERTA},
        "errores_esquema": {"type": "array", "items": {"type": "string"}},
    },
    # Un paquete listo exige los datos mínimos del maestro de terceros.
    "if": {"properties": {"estado": {"enum": [ESTADO_LISTO, ESTADO_LISTO_CON_ALERTAS]}}, "required": ["estado"]},
    "then": {
        "properties": {
            "tercero": {"required": ["nit", "razon_social_o_nombre", "tipo_persona"],
                        "properties": {"nit": {"type": "string"},
                                       "razon_social_o_nombre": {"type": "string", "minLength": 1},
                                       "tipo_persona": {"enum": ["natural", "juridica"]}}},
        }
    },
    "additionalProperties": False,
}

ESQUEMAS_PAQUETES = {"listas_restrictivas": ESQUEMA_PAQUETE_LISTAS, "erp": ESQUEMA_PAQUETE_ERP}


def validar_paquete(paquete):
    """Errores del paquete frente a su esquema (lista vacía si cumple)."""
    import jsonschema
    esquema = ESQUEMAS_PAQUETES.get(paquete.get("tipo_paquete"))
    if esquema is None:
        return [f"tipo_paquete desconocido: {paquete.get('tipo_paquete')!r}"]
    validador = jsonschema.Draft202012Validator(esquema)
    errores = [f"{'/'.join(str(p) for p in e.absolute_path) or '(raíz)'}: {e.message}" for e in validador.iter_errors(paquete)]
    return sorted(errores)


# ---------------------------------------------------------------------
# Utilidades comunes
# ---------------------------------------------------------------------
def _alerta(codigo, mensaje, id_persona=None):
    return {"codigo": codigo, "severidad": SEVERIDAD_ALERTAS_PAQUETE[codigo], "mensaje": mensaje,
            "id_persona": id_persona}


def _estado_desde_alertas(alertas):
    if any(a["severidad"] == SEV_PAQ_BLOQUEO for a in alertas):
        return ESTADO_NO_LISTO
    return ESTADO_LISTO_CON_ALERTAS if alertas else ESTADO_LISTO


def _solo_digitos_paquete(valor):
    return re.sub(r"\D", "", str(valor or ""))


def _texto_o_none(valor):
    texto = " ".join(str(valor).split()) if valor is not None else ""
    return texto or None


def _huella_paquete(paquete):
    """SHA-256 del contenido, sin la hora de generación ni la propia huella: el mismo contenido da la misma huella."""
    base = {k: v for k, v in paquete.items() if k not in ("generado_en", "huella_sha256")}
    return hashlib.sha256(json.dumps(base, sort_keys=True, ensure_ascii=False, default=str).encode("utf-8")).hexdigest()


def _cerrar_paquete(paquete, alertas):
    """Fija alertas, estado y huella; un paquete que incumple su esquema nunca sale como listo."""
    paquete["alertas"] = alertas
    paquete["estado"] = _estado_desde_alertas(alertas)
    paquete["huella_sha256"] = "0" * 64
    errores = validar_paquete(paquete)
    if errores:
        paquete["estado"] = ESTADO_NO_LISTO
        paquete["errores_esquema"] = errores[:20]
    paquete["huella_sha256"] = _huella_paquete(paquete)
    return paquete


def _tercero_base(tramite, tipo_persona, campos):
    def v(nombre):
        return (campos.get(nombre) or {}).get("valor")
    return {
        "nit": _solo_digitos_paquete(v("nit")) or None, "dv": _solo_digitos_paquete(v("dv")) or None,
        "tipo_persona": tipo_persona if tipo_persona in ("natural", "juridica") else None,
        "razon_social_o_nombre": _texto_o_none(v("razon_social") or v("nombre_completo")),
    }


def _alertas_del_tercero(tercero):
    alertas = []
    if not tercero["nit"]:
        alertas.append(_alerta("TERCERO_SIN_NIT", "El trámite no tiene NIT: no se puede identificar al tercero."))
    elif tercero["dv"] is not None and str(calcular_dv_nit(tercero["nit"])) != tercero["dv"]:
        alertas.append(_alerta("NIT_DV_NO_COINCIDE", f"El dígito de verificación {tercero['dv']} no corresponde al NIT "
                                                      f"{tercero['nit']} (esperado {calcular_dv_nit(tercero['nit'])})."))
    if not tercero["razon_social_o_nombre"]:
        alertas.append(_alerta("TERCERO_SIN_NOMBRE", "El tercero no tiene razón social ni nombre."))
    if tercero["tipo_persona"] is None:
        alertas.append(_alerta("TIPO_PERSONA_DESCONOCIDO", "No se pudo determinar si el tercero es persona natural o jurídica."))
    return alertas


def _fuentes_leidas(tramite):
    leidas, faltantes = [], []
    if tramite.get("rut_resultado"):
        leidas.append("rut")
    else:
        faltantes.append("rut")
    if tramite.get("cc_resultado"):
        leidas.append("camara_comercio")
    elif tramite.get("cc_exencion"):
        faltantes.append("camara_comercio (exención declarada)")
    elif tipo_persona_del_tramite(tramite) == "juridica":
        faltantes.append("camara_comercio")
    if tramite.get("cert_bancaria_resultado"):
        leidas.append("certificacion_bancaria")
    return leidas, faltantes


# ---------------------------------------------------------------------
# Paquete para listas restrictivas
# ---------------------------------------------------------------------
def _relacion_representante(cargo, tipo_representacion):
    texto = normalizar_texto_comparacion(f"{cargo or ''} {tipo_representacion or ''}")
    return "representante_legal_suplente" if "SUPLENTE" in texto else "representante_legal"


def _persona_desde_representante(rep):
    return {
        "relaciones": [_relacion_representante(rep.get("cargo_camara_comercio"), rep.get("tipo_representacion_rut"))],
        "nombre": _texto_o_none(rep.get("nombre")),
        "tipo_documento_codigo": rep.get("tipo_documento_codigo"),
        "numero_identificacion": _solo_digitos_paquete(rep.get("numero_identificacion")) or None,
        "dv": None, "identificacion_cruda": None, "participacion_porcentaje": None, "nacionalidad": None,
        "fuentes": list(rep.get("fuente", [])), "confianza": rep.get("confianza"),
        "_conflicto": bool(rep.get("_conflicto_identificacion")),
        "_id_camara": rep.get("numero_identificacion_camara_comercio"),
        "_nombre_camara": rep.get("_nombre_distinto_en_camara_comercio"),
    }


def _persona_desde_socio(socio):
    codigo = socio.get("tipo_documento_codigo")
    crudo = _solo_digitos_paquete(socio.get("identificacion_raw"))
    numero, dv, no_verificable = (crudo or None), None, False
    if codigo == "31" and crudo:
        # En el RUT el número del NIT viene pegado a su dígito de verificación: solo se separa si el dígito cuadra.
        if len(crudo) >= 2 and str(calcular_dv_nit(crudo[:-1])) == crudo[-1]:
            numero, dv = crudo[:-1], crudo[-1]
        else:
            numero, no_verificable = None, True
    try:
        participacion = float(str(socio.get("porcentaje_participacion")).replace(",", "."))
    except (TypeError, ValueError):
        participacion = None
    return {
        "relaciones": ["socio_o_miembro_de_junta_directiva"],
        "nombre": _texto_o_none(socio.get("razon_social_o_nombre")),
        "tipo_documento_codigo": codigo, "numero_identificacion": numero, "dv": dv,
        "identificacion_cruda": crudo if no_verificable else None,
        "participacion_porcentaje": participacion, "nacionalidad": _texto_o_none(socio.get("nacionalidad")),
        "fuentes": ["rut"], "confianza": socio.get("confianza"),
        "_conflicto": False, "_id_camara": None, "_nombre_camara": None, "_no_verificable": no_verificable,
    }


def _fusionar_personas(personas):
    """Una persona que aparece con dos relaciones (representante y socio) con el mismo número es una sola."""
    por_numero, resultado = {}, []
    for p in personas:
        numero = p["numero_identificacion"]
        if numero and numero in por_numero:
            base = por_numero[numero]
            base["relaciones"] = sorted(set(base["relaciones"]) | set(p["relaciones"]))
            base["fuentes"] = sorted(set(base["fuentes"]) | set(p["fuentes"]))
            confianzas = [c for c in (base["confianza"], p["confianza"]) if c is not None]
            base["confianza"] = min(confianzas) if confianzas else None
            for clave in ("participacion_porcentaje", "nacionalidad", "dv"):
                base[clave] = base[clave] if base[clave] is not None else p[clave]
            base["_conflicto"] = base["_conflicto"] or p["_conflicto"]
            base["_nombre_camara"] = base.get("_nombre_camara") or p.get("_nombre_camara")
        else:
            if numero:
                por_numero[numero] = p
            resultado.append(p)
    return resultado


def _evaluar_persona(persona, id_persona, cc_leida, rut_reps_leidas):
    """Alertas de una persona y su estado de revisión."""
    alertas = []
    etiqueta = persona["nombre"] or id_persona
    if not persona["nombre"]:
        alertas.append(_alerta("PERSONA_SIN_NOMBRE", f"{id_persona}: la persona no tiene nombre.", id_persona))
    if persona.get("_no_verificable"):
        alertas.append(_alerta("IDENTIFICACION_NO_VERIFICABLE",
                               f"{etiqueta}: el número de identificación '{persona['identificacion_cruda']}' no se pudo "
                               "separar de su dígito de verificación; revisar contra el documento.", id_persona))
    elif not persona["numero_identificacion"]:
        alertas.append(_alerta("PERSONA_SIN_IDENTIFICACION",
                               f"{etiqueta}: sin número de identificación no se puede consultar en listas.", id_persona))
    es_representante = any(r.startswith("representante_legal") for r in persona["relaciones"])
    if persona["numero_identificacion"] and not persona["tipo_documento_codigo"]:
        alertas.append(_alerta("TIPO_DOCUMENTO_NO_VALIDO",
                               f"{etiqueta}: falta el tipo de documento, que la consulta exige junto con el número.",
                               id_persona))
    elif persona["tipo_documento_codigo"]:
        validacion = validar_tipo_documento(persona["tipo_documento_codigo"],
                                            contexto="representante" if es_representante else None)
        if not validacion["valido"]:
            alertas.append(_alerta("TIPO_DOCUMENTO_NO_VALIDO", f"{etiqueta}: {validacion['advertencia']}", id_persona))
    if persona["_conflicto"]:
        alertas.append(_alerta("CONFLICTO_IDENTIFICACION",
                               f"{etiqueta}: el RUT dice {persona['numero_identificacion']} y la cámara de comercio "
                               f"{persona['_id_camara']} para el mismo nombre; confirmar cuál es.", id_persona))
    if persona["confianza"] is not None and persona["confianza"] < UMBRAL_CONFIANZA_PERSONA:
        alertas.append(_alerta("CONFIANZA_BAJA",
                               f"{etiqueta}: lectura con confianza {persona['confianza']:.2f}, menor que "
                               f"{UMBRAL_CONFIANZA_PERSONA}.", id_persona))
    if es_representante and len(persona["fuentes"]) == 1:
        if persona["fuentes"] == ["rut"] and cc_leida:
            alertas.append(_alerta("PERSONA_EN_UNA_SOLA_FUENTE",
                                   f"{etiqueta}: figura en el RUT pero no en la cámara de comercio.", id_persona))
        elif persona["fuentes"] == ["camara_comercio"] and rut_reps_leidas:
            alertas.append(_alerta("PERSONA_EN_UNA_SOLA_FUENTE",
                                   f"{etiqueta}: figura en la cámara de comercio pero no en el RUT.", id_persona))
    if persona.get("_nombre_camara"):
        alertas.append(_alerta("NOMBRE_DISTINTO_ENTRE_FUENTES",
                               f"{etiqueta}: el RUT y la cámara de comercio dan el mismo número, pero la cámara escribe "
                               f"'{persona['_nombre_camara']}'; confirmar a quién corresponde.", id_persona))
    codigos = {a["codigo"] for a in alertas}
    bloquea = any(a["severidad"] == SEV_PAQ_BLOQUEO for a in alertas)
    if bloquea or codigos & {"CONFIANZA_BAJA", "PERSONA_EN_UNA_SOLA_FUENTE", "NOMBRE_DISTINTO_ENTRE_FUENTES"}:
        estado = "REQUIERE_REVISION"
    elif len(persona["fuentes"]) >= 2:
        estado = "VERIFICADA_ENTRE_FUENTES"
    else:
        estado = "UNA_FUENTE"
    return alertas, estado


def construir_paquete_listas(tramite, ahora=None, version=1):
    """Paquete para consultar al tercero y a sus personas relacionadas en listas restrictivas."""
    ahora = ahora or datetime.now()
    rut = tramite.get("rut_resultado") or {}
    cc = tramite.get("cc_resultado") or {}
    tipo_persona = tipo_persona_del_tramite(tramite)
    tercero = _tercero_base(tramite, tipo_persona, rut.get("campos", {}))
    alertas = _alertas_del_tercero(tercero)
    leidas, faltantes = _fuentes_leidas(tramite)

    personas, cobertura_rut, por_fuente = [], None, {"rut": 0, "camara_comercio": 0}
    if tipo_persona == "juridica":
        num_hojas = rut.get("num_hojas", 1) if rut else 0
        hoja_reps = bool(rut.get("representantes"))
        hoja_socios = "socios" in rut
        cobertura_rut = {"hojas_en_el_documento": num_hojas, "hoja_representantes_leida": hoja_reps,
                         "hoja_socios_leida": hoja_socios}
        if rut and num_hojas < 3:
            alertas.append(_alerta("RUT_SIN_HOJA_REPRESENTANTES",
                                   "El RUT no trae la hoja 3: los representantes del RUT no se pueden verificar."))
            alertas.append(_alerta("RUT_SIN_HOJA_SOCIOS",
                                   "El RUT no trae las hojas 3 y 4: los socios y miembros de junta no se pueden verificar."))

        reps_cc = cc.get("representantes", [])
        tabla_cc_ilegible = any(not r.get("nombre") and not r.get("numero_identificacion") for r in reps_cc)
        if tabla_cc_ilegible:
            alertas.append(_alerta("TABLA_REPRESENTANTES_NO_LEIDA",
                                   "No se pudo leer la tabla de representantes de la cámara de comercio."))
        reps_cc = [r for r in reps_cc if r.get("nombre") or r.get("numero_identificacion")]
        reps_rut = rut.get("representantes", [])
        # Una fuente sirve para el cruce si el documento está y se pudo leer, aunque no haya traído a nadie: una
        # cámara sin representantes, o un RUT de 3 hojas sin la tabla de representantes, es una omisión, no una ausencia.
        cc_para_el_cruce = bool(cc) and not tabla_cc_ilegible
        rut_para_el_cruce = bool(rut) and num_hojas >= 3
        for r in consolidar_representantes(reps_rut, reps_cc):
            personas.append(_persona_desde_representante(r))
        for s in consolidar_socios(rut.get("socios", [])):
            personas.append(_persona_desde_socio(s))
        personas = _fusionar_personas(personas)

        if not any(any(rel.startswith("representante_legal") for rel in p["relaciones"]) for p in personas):
            alertas.append(_alerta("SIN_REPRESENTANTES", "No se encontró ningún representante legal en las fuentes leídas."))

        evaluadas = []
        for i, p in enumerate(personas, 1):
            id_persona = f"P{i:02d}"
            alertas_persona, estado = _evaluar_persona(p, id_persona, cc_para_el_cruce, rut_para_el_cruce)
            alertas.extend(alertas_persona)
            evaluadas.append({
                "id_persona": id_persona, "relaciones": p["relaciones"], "nombre": p["nombre"],
                "tipo_documento_codigo": p["tipo_documento_codigo"], "numero_identificacion": p["numero_identificacion"],
                "dv": p["dv"], "identificacion_cruda": p["identificacion_cruda"],
                "participacion_porcentaje": p["participacion_porcentaje"], "nacionalidad": p["nacionalidad"],
                "fuentes": p["fuentes"], "confianza": p["confianza"], "estado_revision": estado,
                "alertas": [a["codigo"] for a in alertas_persona],
            })
        personas = evaluadas
        suma = sum(p["participacion_porcentaje"] or 0 for p in personas if "socio_o_miembro_de_junta_directiva" in p["relaciones"])
        if suma > 100.0001:
            alertas.append(_alerta("PARTICIPACION_SUPERA_100", f"Las participaciones suman {suma:.2f} %, más de 100 %."))
        socios = [p for p in personas if "socio_o_miembro_de_junta_directiva" in p["relaciones"]]
        if socios and all(p["participacion_porcentaje"] is not None for p in socios) and suma < 99.5:
            alertas.append(_alerta("PARTICIPACION_INCOMPLETA",
                                   f"Las participaciones suman {suma:.2f} %, menos de 100 %: puede faltar algún socio."))
        for p in personas:
            for fuente in p["fuentes"]:
                por_fuente[fuente] = por_fuente.get(fuente, 0) + 1

    a_revisar = sum(1 for p in personas if p["estado_revision"] == "REQUIERE_REVISION")
    paquete = {
        "version_esquema": VERSION_ESQUEMA_PAQUETES, "tipo_paquete": "listas_restrictivas",
        "codigo_tramite": tramite.get("codigo", ""), "version_paquete": version,
        "generado_en": ahora.isoformat(timespec="seconds"), "huella_sha256": "0" * 64,
        "tercero": tercero,
        "personas_relacionadas": personas,
        "cobertura": {
            "fuentes_leidas": leidas, "fuentes_faltantes": faltantes, "rut": cobertura_rut,
            "personas_por_fuente": por_fuente, "personas_halladas": len(personas), "personas_a_revisar": a_revisar,
            "completitud_personas": (round((len(personas) - a_revisar) / len(personas), 4) if personas else None),
            "no_extraido_por_el_prototipo": list(NO_EXTRAIDO_POR_EL_PROTOTIPO),
        },
        "estado": ESTADO_NO_LISTO, "alertas": [], "resultado_consulta_listas": None,
    }
    return _cerrar_paquete(paquete, alertas)


# ---------------------------------------------------------------------
# Paquete para el ERP
# ---------------------------------------------------------------------
_CAMPOS_ERP_OPCIONALES = ("direccion", "ciudad", "correo_electronico", "telefono", "actividad_economica_principal_ciiu")


def _origen_campo(campos, nombre_campo, documento):
    campo = campos.get(nombre_campo) or {}
    if campo.get("valor") in (None, ""):
        return {"origen": "ausente", "documento": documento, "confianza": None}
    return {"origen": "extraido", "documento": documento, "confianza": campo.get("confianza")}


def _alertas_titular_cuenta(tercero, rut, campos_cb):
    """La cuenta debe ser del tercero (o, de forma legítima, de uno de sus representantes): un pago a otro titular
    es un error caro de deshacer."""
    nombre_titular = _texto_o_none((campos_cb.get("nombre_titular") or {}).get("valor"))
    id_titular = _solo_digitos_paquete((campos_cb.get("numero_identificacion_titular") or {}).get("valor"))
    if not nombre_titular and not id_titular:
        return [_alerta("TITULAR_CUENTA_NO_VERIFICABLE",
                        "No se pudo leer el titular de la cuenta (ni nombre ni identificación): no se puede verificar que "
                        "la cuenta sea del tercero.")]
    alertas = []
    nit = tercero.get("nit") or ""
    permitidos = {nit, nit + (tercero.get("dv") or "")}
    reps = rut.get("representantes", [])
    permitidos |= {_solo_digitos_paquete(r.get("numero_identificacion")) for r in reps}
    permitidos.discard("")
    if id_titular and permitidos and id_titular not in permitidos:
        alertas.append(_alerta("TITULAR_CUENTA_IDENTIFICACION_DISTINTA",
                               f"La identificación del titular de la cuenta ({id_titular}) no es la del tercero "
                               f"({nit}) ni la de sus representantes."))
    if nombre_titular:
        comparacion = comparar_titular_cuenta_bancaria(nombre_titular, tercero.get("razon_social_o_nombre"), reps)
        if comparacion.get("coincide") is False:
            alertas.append(_alerta("TITULAR_CUENTA_NOMBRE_DISTINTO",
                                   f"El titular de la cuenta ('{nombre_titular}') no coincide con el tercero "
                                   f"(similitud {comparacion.get('score')})."))
    return alertas


def construir_paquete_erp(tramite, ahora=None, version=1):
    """Paquete para actualizar el maestro de terceros del ERP."""
    ahora = ahora or datetime.now()
    rut = tramite.get("rut_resultado") or {}
    campos_rut, campos_cc = rut.get("campos", {}), (tramite.get("cc_resultado") or {}).get("campos", {})
    cb = tramite.get("cert_bancaria_resultado") or {}
    campos_cb = cb.get("campos", {})
    tipo_persona = tipo_persona_del_tramite(tramite)

    tercero = _tercero_base(tramite, tipo_persona, campos_rut)
    for destino, origen in (("direccion", "direccion_principal"), ("ciudad", "ciudad"),
                            ("correo_electronico", "correo_electronico"), ("telefono", "telefono_1"),
                            ("actividad_economica_principal_ciiu", "actividad_principal_codigo")):
        tercero[destino] = _texto_o_none((campos_rut.get(origen) or {}).get("valor"))
    tercero["tamano_empresa"] = _texto_o_none((campos_cc.get("tamano_empresa") or {}).get("valor"))

    alertas = _alertas_del_tercero(tercero)
    ausentes = [c for c in _CAMPOS_ERP_OPCIONALES if not tercero[c]]
    for c in ausentes:
        alertas.append(_alerta("CAMPO_AUSENTE", f"Falta el campo '{c}' en el RUT."))
    for nombre_campo, etiqueta in (("nit", "NIT"), ("razon_social", "razón social"), ("nombre_completo", "nombre")):
        confianza = (campos_rut.get(nombre_campo) or {}).get("confianza")
        if confianza is not None and confianza < UMBRAL_CONFIANZA_PERSONA:
            alertas.append(_alerta("CAMPO_CRITICO_CONFIANZA_BAJA",
                                   f"El {etiqueta} se leyó con confianza {confianza:.2f}; confirmar contra el documento."))

    medio_pago = tramite.get("medio_pago")
    cuenta = None
    if cb:
        cuenta = {"banco": _texto_o_none((campos_cb.get("banco") or {}).get("valor")),
                  "tipo_cuenta": _texto_o_none((campos_cb.get("tipo_cuenta") or {}).get("valor")),
                  "numero_cuenta": _texto_o_none((campos_cb.get("numero_cuenta") or {}).get("valor")),
                  "nombre_titular": _texto_o_none((campos_cb.get("nombre_titular") or {}).get("valor"))}
    if not medio_pago:
        alertas.append(_alerta("CAMPO_AUSENTE", "No se registró el medio de pago."))
        ausentes.append("medio_pago")
    elif medio_pago == "transferencia" and not (cuenta and cuenta["numero_cuenta"]):
        alertas.append(_alerta("TRANSFERENCIA_SIN_CUENTA",
                               "El pago es por transferencia y no hay número de cuenta en la certificación bancaria."))
    if cuenta and cuenta["numero_cuenta"]:
        confianza = (campos_cb.get("numero_cuenta") or {}).get("confianza")
        if confianza is not None and confianza < UMBRAL_CONFIANZA_PERSONA:
            alertas.append(_alerta("CAMPO_CRITICO_CONFIANZA_BAJA",
                                   f"El número de cuenta se leyó con confianza {confianza:.2f}; confirmar contra el documento."))

    if cuenta and cuenta["numero_cuenta"]:
        alertas.extend(_alertas_titular_cuenta(tercero, rut, campos_cb))

    hallazgos = hallazgos_tributarios(tramite)
    for h in hallazgos:
        accion = ACCION_TRIBUTARIA_POR_SEVERIDAD.get(h["severidad"], ACCION_REVISION)
        codigo = "REGLA_TRIBUTARIA_BLOQUEO" if accion == ACCION_RECHAZAR else "REGLA_TRIBUTARIA_ALERTA"
        alertas.append(_alerta(codigo, f"{h['id']}: {h['mensaje']}"))

    ica = interpretar_ica_bogota(tramite)
    origen ={n: _origen_campo(campos_rut, o, "rut") for n, o in (
        ("nit", "nit"), ("razon_social_o_nombre", "razon_social" if "razon_social" in campos_rut else "nombre_completo"),
        ("direccion", "direccion_principal"), ("ciudad", "ciudad"), ("correo_electronico", "correo_electronico"),
        ("telefono", "telefono_1"), ("actividad_economica_principal_ciiu", "actividad_principal_codigo"))}
    origen["tamano_empresa"] = _origen_campo(campos_cc, "tamano_empresa", "camara_comercio")
    origen["responsabilidades"] = {"origen": "extraido" if rut.get("responsabilidades") else "ausente",
                                   "documento": "rut", "confianza": (campos_rut.get("responsabilidades_count") or {}).get("confianza")}
    origen["ica"] = {"origen": (ica or {}).get("origen", "manual"), "documento": "rut", "confianza": None}
    origen["medio_pago"] = {"origen": "manual" if medio_pago else "ausente", "documento": None, "confianza": None}
    if cuenta:
        for n in ("banco", "tipo_cuenta", "numero_cuenta", "nombre_titular"):
            origen[n] = _origen_campo(campos_cb, n, "certificacion_bancaria")

    leidas, faltantes = _fuentes_leidas(tramite)
    paquete = {
        "version_esquema": VERSION_ESQUEMA_PAQUETES, "tipo_paquete": "erp",
        "codigo_tramite": tramite.get("codigo", ""), "version_paquete": version,
        "generado_en": ahora.isoformat(timespec="seconds"), "huella_sha256": "0" * 64,
        "tercero": tercero,
        "tributario": {
            "responsabilidades": [r["codigo"] for r in rut.get("responsabilidades", []) if r.get("codigo")],
            "banderas_tributarias": rut.get("banderas_tributarias", {}),
            "hallazgos_matriz": hallazgos, "ica": ica,
        },
        "pago": {"medio_pago": medio_pago, "certificacion_bancaria": cuenta},
        "origen_de_campos": origen,
        "cobertura": {"fuentes_leidas": leidas, "fuentes_faltantes": faltantes, "campos_ausentes": sorted(set(ausentes))},
        "estado": ESTADO_NO_LISTO, "alertas": [],
    }
    return _cerrar_paquete(paquete, alertas)


def construir_paquetes(tramite, ahora=None):
    """Los dos paquetes de salida de un trámite. Cada llamada es una versión nueva (rastreo del reproceso)."""
    version = tramite.get("version_paquetes", 0) + 1
    tramite["version_paquetes"] = version
    return {"listas": construir_paquete_listas(tramite, ahora, version), "erp": construir_paquete_erp(tramite, ahora, version)}
