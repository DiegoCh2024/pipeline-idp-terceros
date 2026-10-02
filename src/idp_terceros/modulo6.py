# -*- coding: utf-8 -*-
# ARCHIVO GENERADO — no editar a mano.
# Fuente: Modulo2_Extraccion_RUT.ipynb (celdas 105, 107)
# Regenerar con: python scripts/build_src_from_notebook.py

# =====================================================================
# MÓDULO 6 — RESTRICCIÓN DE FORMATO DE CARGA
# =====================================================================
import os, re, shutil

EXTENSIONES_PERMITIDAS = {".pdf"}


def validar_formato_documento(nombre_archivo):
    _, extension = os.path.splitext(nombre_archivo or "")
    if extension.lower() not in EXTENSIONES_PERMITIDAS:
        return {
            "valido": False,
            "mensaje_usuario": (
                f"Solo se aceptan archivos PDF. El archivo \"{nombre_archivo}\" tiene un "
                "formato distinto — cárguelo nuevamente en formato PDF para continuar."
            ),
        }
    return {"valido": True, "mensaje_usuario": None}


# =====================================================================
# MÓDULO 6 — NOMENCLATURA Y ALMACENAMIENTO
# =====================================================================
RUTA_BASE_REPOSITORIO = "repositorio"

# Minúsculas por preferencia explícita del usuario (más legible al ordenar la carpeta
# del repositorio junto a otros archivos administrativos).
TIPO_DOCUMENTO_SUFIJO = {
    "rut": "rut",
    "camara_comercio": "cc",
    "certificacion_bancaria": "cb",
}


def _carpeta_tramite(ruta_base, nit, codigo_tramite):
    return os.path.join(ruta_base, nit, codigo_tramite)


def siguiente_version_documento(ruta_base, nit, codigo_tramite, tipo_documento):
    sufijo = TIPO_DOCUMENTO_SUFIJO[tipo_documento]
    carpeta = _carpeta_tramite(ruta_base, nit, codigo_tramite)
    if not os.path.isdir(carpeta):
        return 1
    patron = re.compile(rf"^{re.escape(nit)}_{sufijo}_v(\d+)\.pdf$", re.IGNORECASE)
    versiones = []
    for nombre in os.listdir(carpeta):
        m = patron.match(nombre)
        if m:
            versiones.append(int(m.group(1)))
    return (max(versiones) + 1) if versiones else 1


def guardar_documento(ruta_base, nit, codigo_tramite, tipo_documento, ruta_archivo_origen, version=None):
    """
    Copia el documento al repositorio con la nomenclatura fija de la ficha. Devuelve
    `{"valido": False, ...}` sin tocar el sistema de archivos si el formato no es PDF —
    reutiliza `validar_formato_documento` para no duplicar esa regla.
    """
    validacion = validar_formato_documento(ruta_archivo_origen)
    if not validacion["valido"]:
        return validacion

    if tipo_documento not in TIPO_DOCUMENTO_SUFIJO:
        raise ValueError(
            f"tipo_documento desconocido: {tipo_documento!r} "
            "(use 'rut', 'camara_comercio' o 'certificacion_bancaria')"
        )

    if version is None:
        version = siguiente_version_documento(ruta_base, nit, codigo_tramite, tipo_documento)

    carpeta = _carpeta_tramite(ruta_base, nit, codigo_tramite)
    os.makedirs(carpeta, exist_ok=True)
    nombre_final = f"{nit}_{TIPO_DOCUMENTO_SUFIJO[tipo_documento]}_v{version}.pdf"
    ruta_destino = os.path.join(carpeta, nombre_final)
    shutil.copyfile(ruta_archivo_origen, ruta_destino)

    return {"valido": True, "mensaje_usuario": None, "ruta": ruta_destino, "version": version}


def listar_documentos_tramite(ruta_base, nit, codigo_tramite):
    """Documentos guardados para un trámite, agrupados por tipo y ordenados de más reciente
    a más antiguo (ficha 6.3: 'la más reciente es la vigente, las anteriores quedan como
    respaldo histórico consultable')."""
    carpeta = _carpeta_tramite(ruta_base, nit, codigo_tramite)
    if not os.path.isdir(carpeta):
        return {}
    patron = re.compile(rf"^{re.escape(nit)}_(RUT|CC|CB)_v(\d+)\.pdf$", re.IGNORECASE)
    por_tipo = {}
    for nombre in os.listdir(carpeta):
        m = patron.match(nombre)
        if not m:
            continue
        sufijo, version = m.group(1).upper(), int(m.group(2))
        por_tipo.setdefault(sufijo, []).append({"version": version, "ruta": os.path.join(carpeta, nombre)})
    for lista in por_tipo.values():
        lista.sort(key=lambda d: d["version"], reverse=True)
    return por_tipo
