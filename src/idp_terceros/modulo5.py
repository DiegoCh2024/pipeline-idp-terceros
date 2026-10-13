# -*- coding: utf-8 -*-
# ARCHIVO GENERADO — no editar a mano.
# Fuente: Pipeline_IDP_Terceros.ipynb (celdas 91, 93, 95, 97, 99, 101)
# Regenerar con: python scripts/build_src_from_notebook.py

import json
from datetime import datetime

# =====================================================================
# MÓDULO 5 — ESQUEMA Y CONEXIÓN
# =====================================================================
import sqlite3

RUTA_BASE_DATOS_ERP = "erp_simulado.db"


def conectar_erp(ruta=RUTA_BASE_DATOS_ERP):
    conn = sqlite3.connect(ruta)
    conn.row_factory = sqlite3.Row
    conn.execute("""
        CREATE TABLE IF NOT EXISTS terceros (
            nit TEXT PRIMARY KEY,
            tipo_persona TEXT,
            razon_social_o_nombre TEXT,
            direccion TEXT,
            ciudad TEXT,
            correo_electronico TEXT,
            telefono TEXT,
            actividad_economica_principal_ciiu TEXT,
            banderas_tributarias TEXT,
            medio_pago TEXT,
            tamano_empresa TEXT,
            exencion_camara_comercio TEXT,
            codigo_tramite_origen TEXT,
            version_tramite_origen INTEGER,
            fecha_actualizacion TEXT
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS auditoria (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            codigo_tramite TEXT,
            version INTEGER,
            nit TEXT,
            campo TEXT,
            valor_anterior TEXT,
            valor_nuevo TEXT,
            impacto TEXT,
            tipo_evento TEXT,
            origen TEXT,
            fecha TEXT
        )
    """)
    # Consecutivo de trámites: el código TRM-NNNNNN se deriva del id autoincremental, de modo que sobrevive a los
    # reinicios del runtime (antes vivía en un contador en memoria y se reutilizaba TRM-000001).
    conn.execute("""
        CREATE TABLE IF NOT EXISTS tramites (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            codigo TEXT UNIQUE,
            fecha_creacion TEXT
        )
    """)
    conn.commit()
    return conn


def siguiente_codigo_tramite(ruta=None):
    """Reserva el siguiente consecutivo en la base del Módulo 5 y devuelve el código del trámite."""
    conn = conectar_erp(ruta or RUTA_BASE_DATOS_ERP)
    try:
        cursor = conn.execute("INSERT INTO tramites (fecha_creacion) VALUES (?)",
                              (datetime.now().isoformat(timespec="seconds"),))
        codigo = f"TRM-{cursor.lastrowid:06d}"
        conn.execute("UPDATE tramites SET codigo = ? WHERE id = ?", (codigo, cursor.lastrowid))
        conn.commit()
        return codigo
    finally:
        conn.close()


# =====================================================================
# MÓDULO 5 — MOTOR DE DELTAS
# =====================================================================
CAMPOS_ALTO_IMPACTO = {"banderas_tributarias"}


def calcular_delta(anterior, nuevo, campos=None):
    """
    Compara dos diccionarios plano campo->valor y devuelve solo los campos que cambiaron.
    Se reutiliza para dos propósitos (ficha, Módulo 5): comparar una actualización de
    tercero contra el maestro existente, y comparar versiones sucesivas de un mismo trámite
    en el ciclo de corrección — en ambos casos es "versión anterior vs. versión nueva".
    """
    anterior = anterior or {}
    nuevo = nuevo or {}
    claves = campos if campos is not None else sorted(set(anterior) | set(nuevo))
    delta = []
    for clave in claves:
        valor_anterior = anterior.get(clave)
        valor_nuevo = nuevo.get(clave)
        if valor_anterior != valor_nuevo:
            delta.append({
                "campo": clave, "valor_anterior": valor_anterior, "valor_nuevo": valor_nuevo,
                "impacto": "alto" if clave in CAMPOS_ALTO_IMPACTO else "menor",
            })
    return delta


# =====================================================================
# MÓDULO 5 — MAESTRO DE TERCEROS
# =====================================================================
CAMPOS_MAESTRO_TERCEROS = [
    "tipo_persona", "razon_social_o_nombre", "direccion", "ciudad",
    "correo_electronico", "telefono", "actividad_economica_principal_ciiu",
    "banderas_tributarias", "medio_pago", "tamano_empresa", "exencion_camara_comercio",
]
CAMPOS_JSON = {"banderas_tributarias"}  # se guardan serializados, se deserializan al leer


def _valor_para_sql(campo, valor):
    if campo in CAMPOS_JSON and valor is not None:
        return json.dumps(valor, ensure_ascii=False, sort_keys=True)
    return valor


def _obtener_tercero(conn, nit):
    fila = conn.execute("SELECT * FROM terceros WHERE nit = ?", (nit,)).fetchone()
    if not fila:
        return None
    registro = dict(fila)
    for campo in CAMPOS_JSON:
        if registro.get(campo):
            registro[campo] = json.loads(registro[campo])
    return registro


def registrar_en_erp(conn, payload_erp, codigo_tramite, version=1, origen="sistema", metadatos=None):
    """
    Salida esperada del Módulo 5 (ficha): registro actualizado del tercero + log de
    trazabilidad. Si el NIT ya existe en el maestro, calcula el delta contra el registro
    existente antes de sobrescribirlo — creación y actualización usan la misma lógica de
    comparación, solo cambia si había o no un registro previo.
    """
    nit = payload_erp.get("nit")
    if not nit:
        raise ValueError("El payload no trae NIT — no se puede registrar en el ERP simulado.")

    nuevo = {campo: payload_erp.get(campo) for campo in CAMPOS_MAESTRO_TERCEROS}
    anterior = _obtener_tercero(conn, nit)
    tipo_evento = "actualizacion" if anterior else "creacion"
    delta = calcular_delta(anterior, nuevo, campos=CAMPOS_MAESTRO_TERCEROS)
    fecha = datetime.now().isoformat(timespec="seconds")

    valores_sql = [_valor_para_sql(c, nuevo[c]) for c in CAMPOS_MAESTRO_TERCEROS]
    if anterior:
        asignaciones = ", ".join(f"{campo} = ?" for campo in CAMPOS_MAESTRO_TERCEROS)
        conn.execute(
            f"UPDATE terceros SET {asignaciones}, codigo_tramite_origen = ?, "
            "version_tramite_origen = ?, fecha_actualizacion = ? WHERE nit = ?",
            valores_sql + [codigo_tramite, version, fecha, nit],
        )
    else:
        columnas = ["nit"] + CAMPOS_MAESTRO_TERCEROS + ["codigo_tramite_origen", "version_tramite_origen", "fecha_actualizacion"]
        marcadores = ", ".join("?" for _ in columnas)
        conn.execute(
            f"INSERT INTO terceros ({', '.join(columnas)}) VALUES ({marcadores})",
            [nit] + valores_sql + [codigo_tramite, version, fecha],
        )

    for cambio in delta:
        conn.execute(
            "INSERT INTO auditoria (codigo_tramite, version, nit, campo, valor_anterior, "
            "valor_nuevo, impacto, tipo_evento, origen, fecha) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (codigo_tramite, version, nit, cambio["campo"],
             json.dumps(cambio["valor_anterior"], ensure_ascii=False) if cambio["valor_anterior"] is not None else None,
             json.dumps(cambio["valor_nuevo"], ensure_ascii=False) if cambio["valor_nuevo"] is not None else None,
             cambio["impacto"], tipo_evento, origen, fecha),
        )

    # Autorización de tratamiento de datos (Ley 1581, ficha 1.8): se guarda en la trazabilidad, no
    # en los datos del tercero. Solo si el trámite la trae, así los demás flujos no cambian.
    if metadatos and metadatos.get("autorizacion_datos"):
        conn.execute(
            "INSERT INTO auditoria (codigo_tramite, version, nit, campo, valor_anterior, "
            "valor_nuevo, impacto, tipo_evento, origen, fecha) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (codigo_tramite, version, nit, "autorizacion_datos", None,
             json.dumps(metadatos["autorizacion_datos"], ensure_ascii=False, default=str),
             "menor", "autorizacion_datos", origen, fecha),
        )
    conn.commit()
    return {"tipo_evento": tipo_evento, "nit": nit, "campos_modificados": [c["campo"] for c in delta]}


# =====================================================================
# MÓDULO 5 — CICLO DE CORRECCIÓN DE TRÁMITES
# =====================================================================

def registrar_correccion_tramite(conn, codigo_tramite, version_nueva, datos_version_anterior,
                                  datos_version_nueva, nit=None, origen="proveedor"):
    delta = calcular_delta(datos_version_anterior, datos_version_nueva)
    fecha = datetime.now().isoformat(timespec="seconds")
    for cambio in delta:
        conn.execute(
            "INSERT INTO auditoria (codigo_tramite, version, nit, campo, valor_anterior, "
            "valor_nuevo, impacto, tipo_evento, origen, fecha) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (codigo_tramite, version_nueva, nit, cambio["campo"],
             json.dumps(cambio["valor_anterior"], ensure_ascii=False) if cambio["valor_anterior"] is not None else None,
             json.dumps(cambio["valor_nuevo"], ensure_ascii=False) if cambio["valor_nuevo"] is not None else None,
             cambio["impacto"], "correccion_tramite", origen, fecha),
        )
    conn.commit()
    return delta


# =====================================================================
# MÓDULO 5 — CONSULTA DE TRAZABILIDAD
# =====================================================================

def consultar_trazabilidad(conn, codigo_tramite=None, nit=None):
    """Log consultable, indexado por código de trámite (ficha 1.0.2) y NIT."""
    condiciones, parametros = [], []
    if codigo_tramite:
        condiciones.append("codigo_tramite = ?"); parametros.append(codigo_tramite)
    if nit:
        condiciones.append("nit = ?"); parametros.append(nit)
    where = ("WHERE " + " AND ".join(condiciones)) if condiciones else ""
    filas = conn.execute(f"SELECT * FROM auditoria {where} ORDER BY id", parametros).fetchall()
    return [dict(f) for f in filas]


# =====================================================================
# MÓDULO 5 — ORQUESTADOR (integración con el Módulo 4)
# =====================================================================

def procesar_decision_modulo4(conn, payload_erp, codigo_tramite, resultado_modulo4, version=1, metadatos=None):
    decision = resultado_modulo4["enrutamiento"]["decision"]
    if decision != "aprobacion_automatica":
        return {"registrado_en_erp": False, "motivo": resultado_modulo4["enrutamiento"]["motivo"]}
    resultado_registro = registrar_en_erp(conn, payload_erp, codigo_tramite, version=version, metadatos=metadatos)
    return {"registrado_en_erp": True, **resultado_registro}
