# -*- coding: utf-8 -*-
# ARCHIVO GENERADO — no editar a mano.
# Fuente: Modulo2_Extraccion_RUT.ipynb (celdas 69, 71, 73)
# Regenerar con: python scripts/build_src_from_notebook.py

import re
from rapidfuzz import fuzz
from .parametros import PARAMETROS

# =====================================================================
# MÓDULO 3 — UTILIDADES DE COMPARACIÓN DIFUSA
# =====================================================================
from rapidfuzz import fuzz

UMBRAL_COINCIDENCIA_ALTA = PARAMETROS["cruce_modulo3"]["umbral_coincidencia_alta"]    # por debajo de esto ya no se considera "mismo dato"
UMBRAL_COINCIDENCIA_MEDIA = PARAMETROS["cruce_modulo3"]["umbral_coincidencia_media"]   # entre medio y alto: no es discrepancia clara, pero amerita
                                  # revisión humana antes de darlo por bueno


def normalizar_texto_comparacion(s):
    """Mayúsculas, sin tildes, sin puntuación, espacios colapsados — para comparar razón
    social/nombres entre documentos con convenciones de digitación distintas."""
    if not s:
        return ""
    s = s.upper()
    for a, b in (("Á", "A"), ("É", "E"), ("Í", "I"), ("Ó", "O"), ("Ú", "U"), ("Ñ", "N")):
        s = s.replace(a, b)
    s = re.sub(r"[.,]", "", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def similitud_texto(a, b):
    """Score de similitud 0-100, o None si falta alguno de los dos valores (no se puede
    comparar lo que no existe — no se fuerza un score de 0 que sugeriría discrepancia)."""
    a_norm, b_norm = normalizar_texto_comparacion(a), normalizar_texto_comparacion(b)
    if not a_norm or not b_norm:
        return None
    return round(fuzz.ratio(a_norm, b_norm), 1)


def comparar_campo_texto(valor_rut, valor_camara_comercio, nombre_campo):
    """
    Compara un campo de texto entre RUT y Cámara de Comercio (ej. razón social). No es
    bloqueante — el resultado alimenta el score de confiabilidad del Módulo 4, a diferencia
    del cruce de NIT (bloqueante, ver cruzar_rut_camara_comercio).
    """
    if not valor_rut or not valor_camara_comercio:
        return {
            "campo": nombre_campo, "coincide": None, "score": None,
            "valor_rut": valor_rut, "valor_camara_comercio": valor_camara_comercio,
            "motivo": f"Falta el valor de '{nombre_campo}' en "
                      f"{'RUT' if not valor_rut else 'Cámara de Comercio'}.",
        }
    score = similitud_texto(valor_rut, valor_camara_comercio)
    return {
        "campo": nombre_campo,
        "valor_rut": valor_rut, "valor_camara_comercio": valor_camara_comercio,
        "score": score,
        "coincide": score is not None and score >= UMBRAL_COINCIDENCIA_ALTA,
        "revision_sugerida": score is not None and UMBRAL_COINCIDENCIA_MEDIA <= score < UMBRAL_COINCIDENCIA_ALTA,
    }


def comparar_ciiu(codigo_rut, codigo_camara_comercio):
    """El código CIIU es un código, no un texto libre — se compara exacto (sin ceros a la
    izquierda), no con similitud difusa: '0621' y '621' son el mismo código, pero '0621' y
    '0721' no son "casi iguales" solo por compartir 3 de 4 dígitos."""
    if not codigo_rut or not codigo_camara_comercio:
        return {
            "campo": "actividad_economica_ciiu", "coincide": None,
            "valor_rut": codigo_rut, "valor_camara_comercio": codigo_camara_comercio,
            "motivo": "Falta el código CIIU en alguno de los dos documentos.",
        }
    return {
        "campo": "actividad_economica_ciiu",
        "valor_rut": codigo_rut, "valor_camara_comercio": codigo_camara_comercio,
        "coincide": codigo_rut.lstrip("0") == codigo_camara_comercio.lstrip("0"),
    }


def comparar_titular_cuenta_bancaria(nombre_titular_cb, razon_social_o_nombre, representantes):
    """
    El titular de la cuenta bancaria puede ser la empresa misma (lo más común) o, en casos
    legítimos, uno de sus representantes legales — se compara contra ambos y se reporta el
    mejor candidato, no solo contra la razón social.
    """
    if not nombre_titular_cb:
        return {"campo": "titular_cuenta_bancaria", "coincide": None,
                "motivo": "No se pudo extraer el nombre del titular de la certificación bancaria."}
    candidatos = []
    if razon_social_o_nombre:
        candidatos.append(("razon_social_o_nombre", razon_social_o_nombre))
    for rep in representantes or []:
        nombre_rep = rep.get("nombre_completo") or rep.get("nombre")
        if nombre_rep:
            candidatos.append(("representante: " + nombre_rep, nombre_rep))
    if not candidatos:
        return {"campo": "titular_cuenta_bancaria", "coincide": None,
                "valor_certificacion_bancaria": nombre_titular_cb,
                "motivo": "No hay razón social ni representantes para comparar."}
    mejor = max(candidatos, key=lambda c: similitud_texto(nombre_titular_cb, c[1]) or 0)
    score = similitud_texto(nombre_titular_cb, mejor[1])
    return {
        "campo": "titular_cuenta_bancaria",
        "valor_certificacion_bancaria": nombre_titular_cb,
        "mejor_coincidencia_con": mejor[0], "valor_comparado": mejor[1],
        "score": score,
        "coincide": score is not None and score >= UMBRAL_COINCIDENCIA_ALTA,
        "revision_sugerida": score is not None and UMBRAL_COINCIDENCIA_MEDIA <= score < UMBRAL_COINCIDENCIA_ALTA,
    }


# =====================================================================
# MÓDULO 3 — CONSOLIDACIÓN DE REPRESENTANTES Y SOCIOS
# =====================================================================

# La cámara de comercio escribe el tipo de documento como "C.C." o "N.I.T."; la consulta en listas exige el código DIAN.
TIPO_DOCUMENTO_CAMARA_A_DIAN = {"CC": "13", "NIT": "31"}


def _confianza_minima(*personas):
    valores = [p.get("confianza") for p in personas if p.get("confianza") is not None]
    return min(valores) if valores else None


def consolidar_representantes(representantes_rut, representantes_camara_comercio):
    """
    Coincidencia primero por número de identificación (más confiable); si falta en alguno de
    los dos, se recurre a similitud de nombre con el umbral alto (evita fusionar por error a
    dos personas distintas con nombres parecidos).
    """
    consolidado = []
    usados_cc = set()

    for rep_rut in representantes_rut or []:
        id_rut = rep_rut.get("numero_identificacion")
        nombre_rut = rep_rut.get("nombre_completo")
        match_idx = None
        for idx, rep_cc in enumerate(representantes_camara_comercio or []):
            if idx in usados_cc:
                continue
            id_cc = rep_cc.get("numero_identificacion")
            if id_rut and id_cc and id_rut == id_cc:
                match_idx = idx
                break
        if match_idx is None and nombre_rut:
            mejor_score, mejor_idx = 0, None
            for idx, rep_cc in enumerate(representantes_camara_comercio or []):
                if idx in usados_cc:
                    continue
                score = similitud_texto(nombre_rut, rep_cc.get("nombre")) or 0
                if score > mejor_score:
                    mejor_score, mejor_idx = score, idx
            if mejor_score >= UMBRAL_COINCIDENCIA_ALTA:
                match_idx = mejor_idx

        if match_idx is not None:
            usados_cc.add(match_idx)
            rep_cc = representantes_camara_comercio[match_idx]
            id_cc = rep_cc.get("numero_identificacion")
            entrada = {
                "nombre": nombre_rut or rep_cc.get("nombre"),
                "numero_identificacion": id_rut or id_cc,
                "numero_identificacion_camara_comercio": id_cc,
                "tipo_documento_codigo": rep_rut.get("tipo_documento_codigo")
                or TIPO_DOCUMENTO_CAMARA_A_DIAN.get(rep_cc.get("tipo_documento")),
                "cargo_camara_comercio": rep_cc.get("cargo"),
                "tipo_representacion_rut": rep_rut.get("tipo_representacion_texto"),
                "confianza": _confianza_minima(rep_rut, rep_cc),
                "fuente": ["rut", "camara_comercio"],
            }
            nombre_cc = rep_cc.get("nombre")
            if id_rut and id_cc and id_rut == id_cc and nombre_rut and nombre_cc:
                # Mismo número, pero el nombre es otro: se compara sin importar el orden de las palabras
                # ("apellidos nombres" en un documento, "nombres apellidos" en el otro).
                similitud = fuzz.token_sort_ratio(normalizar_texto_comparacion(nombre_rut),
                                                  normalizar_texto_comparacion(nombre_cc))
                if similitud < UMBRAL_COINCIDENCIA_MEDIA:
                    entrada["_nombre_distinto_en_camara_comercio"] = nombre_cc
            if id_rut and id_cc and id_rut != id_cc:
                # Se encontró por nombre, pero los números no coinciden: no se puede dar por la misma persona sin revisar.
                entrada["_conflicto_identificacion"] = True
                entrada["_advertencia"] = (
                    f"El RUT dice {id_rut} y la Cámara de Comercio {id_cc} para el mismo nombre — confirmar cuál es.")
            consolidado.append(entrada)
        else:
            consolidado.append({
                "nombre": nombre_rut,
                "numero_identificacion": id_rut,
                "tipo_documento_codigo": rep_rut.get("tipo_documento_codigo"),
                "tipo_representacion_rut": rep_rut.get("tipo_representacion_texto"),
                "confianza": rep_rut.get("confianza"),
                "fuente": ["rut"],
                "_advertencia": "Presente en el RUT pero no se encontró en Cámara de Comercio — revisar.",
            })

    for idx, rep_cc in enumerate(representantes_camara_comercio or []):
        if idx in usados_cc:
            continue
        consolidado.append({
            "nombre": rep_cc.get("nombre"),
            "numero_identificacion": rep_cc.get("numero_identificacion"),
            "tipo_documento_codigo": TIPO_DOCUMENTO_CAMARA_A_DIAN.get(rep_cc.get("tipo_documento")),
            "cargo_camara_comercio": rep_cc.get("cargo"),
            "confianza": rep_cc.get("confianza"),
            "fuente": ["camara_comercio"],
            "_advertencia": "Presente en Cámara de Comercio pero no se encontró en el RUT — revisar.",
        })

    return consolidado


def consolidar_socios(socios_rut):
    """Ver limitación arriba: solo el RUT trae esta información entre nuestras fuentes."""
    return [{**socio, "fuente": ["rut"]} for socio in (socios_rut or [])]


# =====================================================================
# MÓDULO 3 — ORQUESTADOR
# =====================================================================

def cruzar_documentos(resultado_rut, resultado_cc=None, resultado_cb=None):
    """
    Devuelve un reporte de coincidencias/discrepancias por campo (insumo del score del
    Módulo 4) y, para persona jurídica, la lista consolidada y deduplicada de representantes
    y socios/accionistas — la salida esperada que define la ficha para este módulo.
    """
    campos_rut = resultado_rut.get("campos", {})
    campos_cc = (resultado_cc or {}).get("campos", {})
    campos_cb = (resultado_cb or {}).get("campos", {})

    def v(campos, nombre):
        return (campos.get(nombre) or {}).get("valor")

    razon_social_rut = v(campos_rut, "razon_social") or v(campos_rut, "nombre_completo")
    reporte = {"comparaciones": []}

    if resultado_cc:
        reporte["comparaciones"].append(comparar_campo_texto(
            razon_social_rut, v(campos_cc, "razon_social"), "razon_social",
        ))
        reporte["comparaciones"].append(comparar_ciiu(
            v(campos_rut, "actividad_principal_codigo"), v(campos_cc, "ciiu_principal"),
        ))

    if resultado_cb:
        reporte["comparaciones"].append(comparar_titular_cuenta_bancaria(
            v(campos_cb, "nombre_titular"), razon_social_rut,
            resultado_rut.get("representantes", []),
        ))

    if resultado_rut.get("tipo_persona") == "juridica":
        reporte["representantes_consolidados"] = consolidar_representantes(
            resultado_rut.get("representantes", []),
            (resultado_cc or {}).get("representantes", []),
        )
        reporte["socios_consolidados"] = consolidar_socios(resultado_rut.get("socios", []))
        reporte["tamano_empresa"] = v(campos_cc, "tamano_empresa") if resultado_cc else None

    reporte["discrepancias_para_revision"] = [
        c for c in reporte["comparaciones"]
        if c.get("coincide") is False or c.get("revision_sugerida")
    ]
    return reporte
