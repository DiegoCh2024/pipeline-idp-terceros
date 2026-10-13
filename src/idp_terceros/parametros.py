# -*- coding: utf-8 -*-
# ARCHIVO GENERADO — no editar a mano.
# Fuente: Modulo2_Extraccion_RUT.ipynb (celdas 4)
# Regenerar con: python scripts/build_src_from_notebook.py

# =====================================================================
# PARÁMETROS DEL PROYECTO (T9) — umbrales, pesos y vigencias fuera del código
# =====================================================================
import copy
import hashlib
import json
import os

# Valores por defecto: el cuaderno corre en Colab sin el repositorio, así que lleva su propia copia. Si existe
# config/parametros.yaml, sus valores reemplazan a estos (un nombre que no exista aquí se rechaza: evita errores de
# digitación que cambiarían un umbral sin avisar). Cambiar un valor es editar el YAML; no se toca la lógica.
PARAMETROS_POR_DEFECTO = {
    "version": 1,
    # Política de la organización (no norma): días máximos desde la expedición del documento.
    "vigencias_dias": {"rut": 90, "camara_comercio": 30, "certificacion_bancaria": 30},
    "enlace_invitacion_dias": 15,
    "ocr": {"confianza_minima_rut": 60, "confianza_minima_certificacion": 60},
    "cruce_modulo3": {"umbral_coincidencia_alta": 90, "umbral_coincidencia_media": 70},
    "score_modulo4": {
        "peso_categoria": {"A": 2, "B": 1},
        "peso_confianza_ocr": 0.5,
        "peso_completitud": 0.3,
        "peso_cruce_modulo3": 0.2,
        "penalizacion_por_campo_ajustado": 5,
    },
    "aprobacion_automatica": {"umbral": 92, "estados_paquete_permitidos": ["LISTO"]},
    "paquetes": {"umbral_confianza_persona": 0.8},
}
ESTADOS_DE_PAQUETE = {"LISTO", "LISTO_CON_ALERTAS", "NO_LISTO"}


def _es_numero(valor):
    return isinstance(valor, (int, float)) and not isinstance(valor, bool)


def _fusionar(base, cambios, ruta="parametros"):
    """Devuelve `base` con los valores de `cambios` encima. Rechaza nombres desconocidos y tipos distintos."""
    resultado = copy.deepcopy(base)
    for clave, valor in (cambios or {}).items():
        if clave not in resultado:
            raise ValueError(f"{ruta}.{clave}: parámetro desconocido (¿error de digitación?)")
        actual = resultado[clave]
        if isinstance(actual, dict):
            if not isinstance(valor, dict):
                raise ValueError(f"{ruta}.{clave}: debe ser un grupo de valores")
            resultado[clave] = _fusionar(actual, valor, f"{ruta}.{clave}")
        elif isinstance(actual, list):
            if not isinstance(valor, list):
                raise ValueError(f"{ruta}.{clave}: debe ser una lista")
            resultado[clave] = list(valor)
        elif _es_numero(actual):
            if not _es_numero(valor):
                raise ValueError(f"{ruta}.{clave}: debe ser un número, no {valor!r}")
            resultado[clave] = valor
        else:
            resultado[clave] = valor
    return resultado


def validar_parametros(p):
    """Coherencia entre parámetros: lo que un error de edición podría romper sin que ninguna prueba lo note."""
    s = p["score_modulo4"]
    suma = s["peso_confianza_ocr"] + s["peso_completitud"] + s["peso_cruce_modulo3"]
    if abs(suma - 1.0) > 1e-9:
        raise ValueError(f"los pesos del score deben sumar 1 y suman {suma}")
    if not 0 <= p["aprobacion_automatica"]["umbral"] <= 100:
        raise ValueError("el umbral de aprobación automática debe estar entre 0 y 100")
    desconocidos = set(p["aprobacion_automatica"]["estados_paquete_permitidos"]) - ESTADOS_DE_PAQUETE
    if desconocidos:
        raise ValueError(f"estados de paquete desconocidos: {sorted(desconocidos)}")
    if "NO_LISTO" in p["aprobacion_automatica"]["estados_paquete_permitidos"]:
        raise ValueError("un paquete NO_LISTO no puede permitir la aprobación automática")
    c = p["cruce_modulo3"]
    if not c["umbral_coincidencia_media"] < c["umbral_coincidencia_alta"]:
        raise ValueError("el umbral de coincidencia media debe ser menor que el de coincidencia alta")
    if not 0 <= p["paquetes"]["umbral_confianza_persona"] <= 1:
        raise ValueError("el umbral de confianza de la persona debe estar entre 0 y 1")
    return p


def _hash_de(parametros):
    return hashlib.sha256(json.dumps(parametros, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()[:16]


def _ruta_de_parametros(ruta=None):
    candidatas = [ruta, os.environ.get("IDP_PARAMETROS"), os.path.join("config", "parametros.yaml")]
    try:
        raiz = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        candidatas.append(os.path.join(raiz, "config", "parametros.yaml"))
    except NameError:  # en el cuaderno no existe __file__
        pass
    return next((c for c in candidatas if c and os.path.isfile(c)), None)


def cargar_parametros(ruta=None):
    """(parámetros efectivos, origen). El origen dice de qué archivo salieron y trae un hash de los valores efectivos, que
    se registra en cada resultado para saber con qué configuración se obtuvo."""
    archivo = _ruta_de_parametros(ruta)
    cambios = None
    if archivo:
        try:
            import yaml
        except ImportError:
            archivo = None
        else:
            with open(archivo, encoding="utf-8") as f:
                cambios = yaml.safe_load(f) or {}
    efectivos = validar_parametros(_fusionar(PARAMETROS_POR_DEFECTO, cambios))
    return efectivos, {"archivo": archivo, "hash": _hash_de(efectivos)}


PARAMETROS, PARAMETROS_ORIGEN = cargar_parametros()
