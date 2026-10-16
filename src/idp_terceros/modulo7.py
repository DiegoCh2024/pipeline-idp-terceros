# -*- coding: utf-8 -*-
# ARCHIVO GENERADO — no editar a mano.
# Fuente: Pipeline_IDP_Terceros.ipynb (celdas 115, 117, 119, 121, 123)
# Regenerar con: python scripts/build_src_from_notebook.py

from .modulo1 import (
    TRAMITES, construir_payload_tercero, cerrar_tramite, FLUJO_VINCULACION, motivos_revision_obligatoria,
)
from .modulo3 import cruzar_documentos
from .modulo4 import evaluar_modulo4, motivos_por_paquetes
from .modulo5 import conectar_erp, registrar_en_erp, procesar_decision_modulo4
from .paquetes import construir_paquetes
import re
import json
from datetime import datetime

# =====================================================================
# MÓDULO 1 (EXT.) — CATÁLOGO DE TIPIFICACIÓN Y DETECTORES DE CALIDAD
# =====================================================================
CATALOGO_TIPIFICACION_REVISION = {
    "DOC_VENCIDO": "Documento vencido (fuera del plazo de vigencia permitido)",
    "DATO_ILEGIBLE": "Un campo no se pudo leer con confianza suficiente (baja calidad de imagen u OCR)",
    "DISCREPANCIA_NIT": "El NIT no coincide entre el RUT y la Cámara de Comercio",
    "DISCREPANCIA_RAZON_SOCIAL": "La razón social no coincide entre documentos",
    "DISCREPANCIA_TITULAR_BANCARIO": "El titular de la certificación bancaria no coincide con la razón social ni con ningún representante",
    "TELEFONO_SIN_INDICATIVO": "El teléfono extraído no incluye el indicativo de ciudad (ej. 7 dígitos en vez de 10)",
    "DOCUMENTO_INCOMPLETO": "Faltan hojas/páginas esperadas del documento",
    "COMPLIANCE_COINCIDENCIA": "Coincidencia en listas restrictivas (simulado, SAGRILAFT/OFAC/PEP)",
    "CALIDAD_ESCANEO_BAJA": "El documento es un escaneo de baja calidad, con varios campos de baja confianza",
    "OTRO": "Otro motivo -- especificar en la observación",
}


def detectar_telefono_sin_indicativo(numero):
    """
    Heurística (no una regla oficial de numeración telefónica): un teléfono colombiano
    completo con indicativo de ciudad normalmente tiene 10 dígitos; si el extraído tiene
    exactamente 7, es indicio de que falta el indicativo -- se sugiere para revisión, no se
    rechaza el documento solo por esto.
    """
    digitos = re.sub(r"\D", "", numero or "")
    if digitos and len(digitos) == 7:
        return {
            "alerta": True,
            "tipificacion": "TELEFONO_SIN_INDICATIVO",
            "detalle": (
                f"El teléfono extraído ('{numero}') tiene {len(digitos)} dígitos; un número "
                "colombiano completo con indicativo de ciudad normalmente tiene 10 -- puede "
                "faltar el indicativo en el documento o en la extracción."
            ),
        }
    return {"alerta": False}


def sugerir_tipificaciones(tramite):
    """
    Combina las señales que ya calculan los Módulos 3/4 (discrepancias, compliance) con
    heurísticas de calidad de dato para PRE-LLENAR al revisor con motivos sugeridos -- el
    revisor decide; esto solo evita releer todo el JSON para encontrar lo que ya se detectó.
    """
    sugerencias = []

    reporte_cruce = tramite.get("reporte_cruce") or {}
    mapa_campo_tipificacion = {
        "razon_social": "DISCREPANCIA_RAZON_SOCIAL",
        "titular_cuenta_bancaria": "DISCREPANCIA_TITULAR_BANCARIO",
    }
    for disc in reporte_cruce.get("discrepancias_para_revision", []):
        codigo = mapa_campo_tipificacion.get(disc.get("campo"), "OTRO")
        sugerencias.append({"tipificacion": codigo, "detalle": disc})

    resultado_modulo4 = tramite.get("resultado_modulo4") or {}
    if (resultado_modulo4.get("compliance") or {}).get("coincidencia"):
        sugerencias.append({"tipificacion": "COMPLIANCE_COINCIDENCIA", "detalle": resultado_modulo4["compliance"]})

    # Documento vencido que la política del flujo dejó pasar (gestión interna, ficha 1.8):
    # queda tipificado para la métrica de mejora continua.
    for etiqueta, clave in (("RUT", "rut_resultado"), ("Cámara de Comercio", "cc_resultado")):
        resultado_doc = tramite.get(clave) or {}
        if "DOC_VENCIDO" in resultado_doc.get("tipificaciones_sugeridas", []):
            sugerencias.append({
                "tipificacion": "DOC_VENCIDO",
                "detalle": {
                    "documento": etiqueta,
                    "vigencia": resultado_doc.get("vigencia"),
                    "ultimo_ano_renovado": resultado_doc.get("ultimo_ano_renovado_vigente"),
                },
            })

    campos_rut = (tramite.get("rut_resultado") or {}).get("campos", {})
    for nombre_campo in ("telefono_1", "telefono_2"):
        numero = (campos_rut.get(nombre_campo) or {}).get("valor")
        alerta = detectar_telefono_sin_indicativo(numero)
        if alerta["alerta"]:
            sugerencias.append({"tipificacion": alerta["tipificacion"], "detalle": alerta})

    return sugerencias


# =====================================================================
# MÓDULO 1 (EXT.) — CIERRE COMPLETO (conecta Módulos 3, 4 y 5)
# =====================================================================

def _conexion_erp_hilo():
    """
    Hueco real encontrado al probar la demo en Colab: Gradio ejecuta cada callback en un
    hilo de trabajo distinto (vía anyio.to_thread.run_sync), y un objeto sqlite3.Connection
    no se puede reutilizar entre hilos -- falla con
    "SQLite objects created in a thread can only be used in that same thread". Antes se
    guardaba una única conexión global (CONEXION_ERP_DEMO) creada en el hilo principal; se
    reemplaza por abrir una conexión nueva cada vez que un callback la necesita -- abrir un
    archivo SQLite es barato, y conectar_erp() ya es idempotente (CREATE TABLE IF NOT EXISTS).
    """
    return conectar_erp()


def procesar_cierre_completo(codigo, nombre_diligencia, cargo_diligencia, veracidad,
                             autorizacion_declarada=False, medio_autorizacion=None, medio_autorizacion_otro=None):
    resultado_cierre = cerrar_tramite(
        codigo, nombre_diligencia, cargo_diligencia, veracidad,
        autorizacion_declarada, medio_autorizacion, medio_autorizacion_otro,
    )
    if "error" in resultado_cierre:
        return resultado_cierre

    tramite = TRAMITES[codigo]
    reporte_cruce = cruzar_documentos(
        tramite.get("rut_resultado") or {}, tramite.get("cc_resultado"), tramite.get("cert_bancaria_resultado"),
    )
    # Los paquetes de salida se construyen ANTES de decidir: la aprobación automática exige que estén en un estado
    # permitido. Si construir_paquetes no está disponible (en el cuaderno, la celda de paquetes sin ejecutar), el cierre
    # falla con NameError en vez de seguir sin paquetes y aprobar sin verificarlos.
    paquetes = construir_paquetes(tramite)
    resultado_modulo4 = evaluar_modulo4(
        tramite.get("rut_resultado") or {}, tramite.get("cc_resultado"), tramite.get("cert_bancaria_resultado"),
        reporte_cruce, medio_pago=tramite.get("medio_pago"),
        flujo=tramite.get("flujo", FLUJO_VINCULACION),
        motivos_revision_obligatoria=motivos_revision_obligatoria(tramite),
        motivos_paquetes=motivos_por_paquetes(paquetes),
    )
    tramite["reporte_cruce"] = reporte_cruce
    tramite["resultado_modulo4"] = resultado_modulo4

    decision = resultado_modulo4["enrutamiento"]["decision"]
    if decision == "aprobacion_automatica":
        # Marca de tiempo de la decisión final (medición del OE4); los metadatos del payload se
        # reconstruyen después de fijarla para que la trazabilidad la incluya.
        tramite["t_decision_final"] = datetime.now()
        resultado_cierre["metadatos_tramite"] = construir_payload_tercero(tramite)["metadatos_tramite"]
        tramite["resultado_erp"] = procesar_decision_modulo4(
            _conexion_erp_hilo(), resultado_cierre["erp"], codigo, resultado_modulo4,
            metadatos=resultado_cierre["metadatos_tramite"],
        )
        tramite["estado"] = "aprobado_automatico"
    else:
        tramite["estado"] = "pendiente_revision_humana"

    resultado_cierre["revision"] = {
        "decision": decision,
        "motivo": resultado_modulo4["enrutamiento"]["motivo"],
        "score_extraccion": resultado_modulo4["score_extraccion"],
        "motivos_paquetes": resultado_modulo4["enrutamiento"].get("motivos_paquetes", []),
    }
    if paquetes is not None:
        resultado_cierre["paquetes"] = paquetes
    return resultado_cierre


# =====================================================================
# MÓDULO 1 (EXT.) — PERSISTENCIA DE REVISIÓN MANUAL
# =====================================================================

def _asegurar_tabla_revision_manual(conn):
    conn.execute("""
        CREATE TABLE IF NOT EXISTS revision_manual (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            codigo_tramite TEXT,
            nit TEXT,
            decision TEXT,
            tipificaciones TEXT,
            observacion TEXT,
            revisor TEXT,
            fecha TEXT
        )
    """)
    conn.commit()


def registrar_revision_manual(conn, codigo_tramite, nit, decision, tipificaciones, observacion, revisor):
    _asegurar_tabla_revision_manual(conn)
    conn.execute(
        "INSERT INTO revision_manual (codigo_tramite, nit, decision, tipificaciones, observacion, revisor, fecha) "
        "VALUES (?, ?, ?, ?, ?, ?, ?)",
        (codigo_tramite, nit, decision, json.dumps(tipificaciones, ensure_ascii=False),
         observacion, revisor, datetime.now().isoformat(timespec="seconds")),
    )
    conn.commit()


# =====================================================================
# MÓDULO 1 (EXT.) — DECISIÓN DE REVISIÓN MANUAL
# =====================================================================

def obtener_tramites_pendientes_revision():
    return [codigo for codigo, t in TRAMITES.items() if t.get("estado") == "pendiente_revision_humana"]


def obtener_detalle_revision(codigo_tramite):
    tramite = TRAMITES.get(codigo_tramite)
    if not tramite:
        return None
    return {
        "codigo": codigo_tramite,
        "estado_tramite": tramite.get("estado"),
        "payload": construir_payload_tercero(tramite),
        "score_extraccion": (tramite.get("resultado_modulo4") or {}).get("score_extraccion"),
        "compliance": (tramite.get("resultado_modulo4") or {}).get("compliance"),
        "discrepancias": (tramite.get("reporte_cruce") or {}).get("discrepancias_para_revision", []),
        "sugerencias_tipificacion": sugerir_tipificaciones(tramite),
        "documentos": {
            "rut": tramite.get("rut_archivo_ruta"),
            "camara_comercio": tramite.get("cc_archivo_ruta"),
            "certificacion_bancaria": tramite.get("cb_archivo_ruta"),
        },
    }


def decidir_revision_manual(conn, codigo_tramite, decision, tipificaciones, observacion, revisor):
    """
    decision: "aprobado" o "devuelto". Si se aprueba, se escribe en el ERP simulado (Módulo
    5) con origen=revisor -- misma tabla que la aprobación automática, pero con trazabilidad
    de que fue una decisión manual. Si se devuelve, el ERP no se toca; el trámite queda
    marcado para que el proveedor corrija.
    """
    tramite = TRAMITES.get(codigo_tramite)
    if not tramite:
        return {"error": "Trámite no encontrado."}
    if decision not in ("aprobado", "devuelto"):
        raise ValueError("decision debe ser 'aprobado' o 'devuelto'")
    if decision == "devuelto" and not tipificaciones:
        return {"error": "Debe seleccionar al menos un motivo de tipificación para devolver el trámite."}

    if decision == "aprobado":
        # Sin NIT no hay a quién registrar en el ERP. Se valida ANTES de escribir nada (ni la revisión ni la hora
        # de decisión): si no, quedaría anotada una aprobación que nunca llegó al ERP.
        nit_del_tramite = ((tramite.get("rut_resultado") or {}).get("campos", {}).get("nit") or {}).get("valor")
        if not nit_del_tramite:
            return {"error": "El trámite no tiene RUT cargado (sin NIT no se puede registrar en el ERP): "
                             "cargue el RUT en el Portal del proveedor antes de aprobarlo."}

    # Marca de tiempo de la decisión final del analista (medición del OE4), antes de armar el
    # payload para que los metadatos de trazabilidad la incluyan.
    tramite["t_decision_final"] = datetime.now()
    payload = construir_payload_tercero(tramite)
    nit = payload["erp"].get("nit")
    registrar_revision_manual(conn, codigo_tramite, nit, decision, tipificaciones, observacion, revisor)

    if decision == "aprobado":
        resultado_erp = registrar_en_erp(conn, payload["erp"], codigo_tramite, origen=revisor or "revisor_humano",
                                         metadatos=payload["metadatos_tramite"])
        tramite["estado"] = "aprobado_manual"
        tramite["resultado_erp"] = resultado_erp
        return {"registrado_en_erp": True, **resultado_erp}

    tramite["estado"] = "devuelto_para_correccion"
    tramite["devolucion"] = {
        "tipificaciones": tipificaciones, "observacion": observacion, "revisor": revisor,
        "fecha": datetime.now(),
    }
    return {
        "registrado_en_erp": False,
        "mensaje": "Trámite devuelto al proveedor para corrección.",
        "tipificaciones": tipificaciones, "observacion": observacion,
    }


# =====================================================================
# MÓDULO 1 (EXT.) — MÉTRICAS DE MEJORA CONTINUA
# =====================================================================

def contar_tipificaciones(conn, decision=None):
    _asegurar_tabla_revision_manual(conn)
    condicion = "WHERE decision = ?" if decision else ""
    parametros = [decision] if decision else []
    filas = conn.execute(f"SELECT tipificaciones FROM revision_manual {condicion}", parametros).fetchall()
    conteo = {}
    for fila in filas:
        for codigo in json.loads(fila["tipificaciones"] or "[]"):
            conteo[codigo] = conteo.get(codigo, 0) + 1
    return dict(sorted(conteo.items(), key=lambda kv: kv[1], reverse=True))
