# -*- coding: utf-8 -*-
# ARCHIVO GENERADO — no editar a mano.
# Fuente: Pipeline_IDP_Terceros.ipynb (celdas 79, 81, 83)
# Regenerar con: python scripts/build_src_from_notebook.py

from .parametros import PARAMETROS, PARAMETROS_ORIGEN
from .modulo3 import normalizar_texto_comparacion
from .modulo1 import FLUJO_VINCULACION, DOCUMENTOS_POR_FLUJO

# =====================================================================
# MÓDULO 4 — SCORE DE CONFIABILIDAD DE LA EXTRACCIÓN
# =====================================================================

PESO_CATEGORIA = dict(PARAMETROS["score_modulo4"]["peso_categoria"])  # los campos categoría A pesan más que los B (ficha 4.1)

PESO_CONFIANZA_OCR = PARAMETROS["score_modulo4"]["peso_confianza_ocr"]
PESO_COMPLETITUD = PARAMETROS["score_modulo4"]["peso_completitud"]
PESO_CRUCE_MODULO_3 = PARAMETROS["score_modulo4"]["peso_cruce_modulo3"]
PENALIZACION_POR_CAMPO_AJUSTADO = PARAMETROS["score_modulo4"]["penalizacion_por_campo_ajustado"]  # puntos porcentuales restados por cada campo corregido a mano


def confianza_ocr_promedio_ponderada(*resultados):
    """
    Promedio de la confianza de cada campo extraído (RUT + Cámara de Comercio +
    certificación bancaria), ponderado por su categoría A/B — nunca incluye campos
    categoría C porque esos nunca se extraen automáticamente (siempre son manuales, no
    aparecen en ningún diccionario `campos`). None si no hay ningún campo para promediar.
    """
    suma_pesada, suma_pesos = 0.0, 0.0
    for resultado in resultados:
        if not resultado:
            continue
        for campo in resultado.get("campos", {}).values():
            confianza = campo.get("confianza")
            if confianza is None:
                continue
            peso = PESO_CATEGORIA.get(campo.get("categoria"), 1)
            suma_pesada += peso * confianza
            suma_pesos += peso
    return (suma_pesada / suma_pesos) if suma_pesos else None


def _completitud_hojas_rut(resultado_rut):
    """Completitud (0-1) del RUT según las hojas que el documento realmente debería traer."""
    if resultado_rut.get("tipo_persona") != "juridica":
        return 1.0  # persona natural: solo hoja 1, siempre completa si estado==OK
    # (nombre, página donde debería estar si existe, clave esperada en resultado_rut)
    hojas_juridica = [("hoja2", 2, "estado_actual"), ("hoja3", 3, "representantes"), ("hoja4", 4, "socios")]
    num_hojas = resultado_rut.get("num_hojas", 1)
    hojas_aplicables = [clave for _, pagina, clave in hojas_juridica if num_hojas >= pagina]
    presentes = sum(1 for clave in hojas_aplicables if clave in resultado_rut)
    return (1 + presentes) / (1 + len(hojas_aplicables))


def completitud_documental(resultado_rut, resultado_cc=None, resultado_cb=None, medio_pago=None,
                           flujo=FLUJO_VINCULACION):
    """
    Promedio ponderado (0-1) de las fuentes documentales esperadas que realmente están
    presentes. Para persona jurídica cuenta las hojas 2/3/4 del RUT que el documento
    realmente debería traer según su propio número de páginas (la hoja 5 — Revisor Fiscal —
    queda fuera, es categoría C-opcional). Cámara de Comercio reduce completitud si falta
    (ficha 4.1: "no es un error, pero reduce la cantidad de fuentes disponibles para
    validar"), pero con un peso distinto según sea obligatoria (jurídica) u opcional
    (natural) — de lo contrario una persona natural que correctamente NO aportó Cámara de
    Comercio (el caso más común, ficha 1.1) quedaría con completitud capada a la mitad para
    siempre, aunque no haya hecho nada mal. Certificación bancaria solo cuenta cuando el
    medio de pago es transferencia (con tarjeta de crédito no aplica).

    Caso real confirmado (ficha, sección 7.2, trámite 9001500086): un RUT de persona
    jurídica sin socios/accionistas que declarar simplemente no trae la hoja 4 en el PDF —
    el pie de página del documento real dice "Página 2 de 3", es decir, el documento tiene
    3 hojas, no 4. Contar la hoja 4 como "faltante" en ese caso penalizaría un documento
    perfectamente completo. Por eso se usa `num_hojas` (el número real de páginas del PDF,
    no cuántas hojas se lograron parsear) para decidir qué hojas son exigibles antes de
    penalizar por su ausencia — solo una hoja que el documento SÍ tiene pero que no se pudo
    parsear cuenta como una falla de completitud real.
    """
    componentes = []  # lista de (peso, valor 0-1)
    cc_presente = bool(resultado_cc and resultado_cc.get("estado") == "OK")

    documentos_flujo = DOCUMENTOS_POR_FLUJO.get(flujo)
    if documentos_flujo is not None:
        # Flujo con matriz propia (gestión interna, ficha 1.8): solo cuentan los documentos
        # exigibles del flujo. La Cámara de Comercio de una persona natural no existe en el
        # cálculo, así que su ausencia no penaliza -- a diferencia de vinculación, donde la de
        # la natural pesa un poco. La certificación bancaria solo cuenta si se pactó transferencia.
        exigibles = documentos_flujo["juridica" if resultado_rut.get("tipo_persona") == "juridica" else "natural"]
        componentes.append((2, _completitud_hojas_rut(resultado_rut)))
        if "camara_comercio" in exigibles:
            componentes.append((2, 1.0 if cc_presente else 0.0))
        if medio_pago == "transferencia":
            componentes.append((2, 1.0 if (resultado_cb and resultado_cb.get("estado") == "OK") else 0.0))
        peso_total = sum(peso for peso, _ in componentes)
        return sum(peso * valor for peso, valor in componentes) / peso_total

    componentes.append((2, _completitud_hojas_rut(resultado_rut)))
    # Cámara de Comercio: obligatoria para persona jurídica; opcional para natural (pesa, pero
    # no como un faltante grave).
    peso_camara_comercio = 2 if resultado_rut.get("tipo_persona") == "juridica" else 0.5
    componentes.append((peso_camara_comercio, 1.0 if cc_presente else 0.0))

    if medio_pago == "transferencia":
        componentes.append((2, 1.0 if (resultado_cb and resultado_cb.get("estado") == "OK") else 0.0))

    peso_total = sum(peso for peso, _ in componentes)
    return sum(peso * valor for peso, valor in componentes) / peso_total


def resultado_cruce_score(reporte_cruce):
    """Promedio de los scores de comparación del Módulo 3 (0-100), o None si no hubo ningún
    campo comparable (ej. trámite sin Cámara de Comercio ni certificación bancaria) — no se
    inventa un valor neutro que distorsionaría el score final."""
    if not reporte_cruce:
        return None
    scores = [c["score"] for c in reporte_cruce.get("comparaciones", []) if c.get("score") is not None]
    return (sum(scores) / len(scores)) if scores else None


def calcular_score_extraccion(resultado_rut, resultado_cc=None, resultado_cb=None,
                               reporte_cruce=None, medio_pago=None,
                               campos_ajustados_manualmente=0, flujo=FLUJO_VINCULACION):
    """
    Score_extracción = w1×Confianza_OCR + w2×Completitud + w3×Cruce_Módulo_3 −
    Penalización×N_campos_ajustados_manualmente (ficha 4.1). Si algún componente no se puede
    calcular (ej. sin Módulo 3 que cruzar), se excluye y se renormalizan los pesos restantes
    en vez de forzarle un valor inventado.
    """
    confianza = confianza_ocr_promedio_ponderada(resultado_rut, resultado_cc, resultado_cb)
    completitud = completitud_documental(resultado_rut, resultado_cc, resultado_cb, medio_pago, flujo=flujo)
    cruce = resultado_cruce_score(reporte_cruce)

    componentes = [
        (PESO_CONFIANZA_OCR, confianza * 100 if confianza is not None else None),
        (PESO_COMPLETITUD, completitud * 100),
        (PESO_CRUCE_MODULO_3, cruce),
    ]
    validos = [(peso, valor) for peso, valor in componentes if valor is not None]
    if not validos:
        return {"score": None, "motivo": "No hay información suficiente para calcular el score."}

    peso_total = sum(peso for peso, _ in validos)
    score_base = sum(peso * valor for peso, valor in validos) / peso_total
    penalizacion = PENALIZACION_POR_CAMPO_AJUSTADO * campos_ajustados_manualmente
    score_final = max(0.0, score_base - penalizacion)

    return {
        "score": round(score_final, 1),
        "confianza_ocr_promedio_ponderada": round(confianza, 3) if confianza is not None else None,
        "completitud_documental": round(completitud * 100, 1),
        "resultado_cruce_modulo3": round(cruce, 1) if cruce is not None else None,
        "penalizacion_por_ajustes_manuales": penalizacion,
        "campos_ajustados_manualmente": campos_ajustados_manualmente,
    }


# =====================================================================
# MÓDULO 4 — COMPLIANCE SIMULADO
# =====================================================================
LISTA_RESTRICTIVA_SIMULADA_NIT = {"900000000"}
LISTA_RESTRICTIVA_SIMULADA_NOMBRES = {"PERSONA DE PRUEBA COMPLIANCE"}


def evaluar_compliance_simulado(nit, nombres_a_verificar):
    nombres_lista_normalizados = {normalizar_texto_comparacion(n) for n in LISTA_RESTRICTIVA_SIMULADA_NOMBRES}
    coincidencias = []
    if nit and nit in LISTA_RESTRICTIVA_SIMULADA_NIT:
        coincidencias.append({"tipo": "nit", "valor": nit})
    for nombre in nombres_a_verificar or []:
        if nombre and normalizar_texto_comparacion(nombre) in nombres_lista_normalizados:
            coincidencias.append({"tipo": "nombre", "valor": nombre})
    return {
        "coincidencia": bool(coincidencias),
        "detalle": coincidencias,
        "nota": "Consulta a listas restrictivas SIMULADA (SAGRILAFT/OFAC/PEP) — ver ficha, Módulo 0.",
    }


# =====================================================================
# MÓDULO 4 — ENRUTAMIENTO Y ORQUESTADOR
# =====================================================================
# Umbral del score de extracción para aprobar sin revisión humana. Decisión del autor (11 de octubre de 2026): se baja
# de 95 a 92. Motivo: ningún documento real ni de los generados por el proyecto superó el 95 % (los PDF sintéticos
# completos de personas jurídicas dan 94,8 %), de modo que con 95 todo trámite iba a revisión. Límites que conviene
# tener presentes (docs/umbral-aprobacion-automatica.md): el puntaje se construye con confianzas fijas que asigna el
# propio extractor, no con errores medidos, así que el umbral no está calibrado contra errores reales; y la decisión
# no consulta el estado de los paquetes de salida.
UMBRAL_APROBACION_AUTOMATICA = PARAMETROS["aprobacion_automatica"]["umbral"]


# Estados de los paquetes de salida (listas y ERP) con los que se permite aprobar sin revisión humana. Por defecto, solo
# LISTO: un paquete LISTO_CON_ALERTAS pide que alguien lo mire (por definición), y uno NO_LISTO tiene un bloqueo. Para
# relajarlo, agregar "LISTO_CON_ALERTAS" a la tupla. Decisión del autor, 11 de octubre de 2026.
ESTADOS_PAQUETE_QUE_PERMITEN_APROBACION_AUTOMATICA = tuple(PARAMETROS["aprobacion_automatica"]["estados_paquete_permitidos"])


def motivos_por_paquetes(paquetes):
    """Motivos por los que los paquetes de salida no permiten aprobar solo. [] si todos están en un estado permitido
    o si los paquetes no existen (el módulo de paquetes no está cargado)."""
    motivos = []
    for nombre, paquete in (paquetes or {}).items():
        estado = paquete.get("estado")
        if estado not in ESTADOS_PAQUETE_QUE_PERMITEN_APROBACION_AUTOMATICA:
            codigos = sorted({a["codigo"] for a in paquete.get("alertas", [])})
            motivos.append(f"paquete {'para listas' if nombre == 'listas' else 'para el ERP'}: {estado}"
                           + (f" ({', '.join(codigos)})" if codigos else ""))
    return motivos


def decidir_enrutamiento(score_extraccion, compliance, motivos_revision_obligatoria=None, motivos_paquetes=None):
    if compliance and compliance.get("coincidencia"):
        return {
            "decision": "revision_humana",
            "motivo": "Coincidencia en listas restrictivas (simulado) — va a revisión sin importar el score.",
            "score_extraccion": score_extraccion,
        }
    if motivos_revision_obligatoria:
        # Un documento vencido que la política del flujo dejó pasar (ficha 1.8) o una exención
        # declarada a mano: nunca aprobación automática, aunque el score supere el umbral.
        return {
            "decision": "revision_humana",
            "motivo": "Revisión humana obligatoria — " + "; ".join(motivos_revision_obligatoria) + ".",
            "score_extraccion": score_extraccion,
            "revision_humana_obligatoria": True,
        }
    if score_extraccion is not None and score_extraccion >= UMBRAL_APROBACION_AUTOMATICA and motivos_paquetes:
        # El score alcanza, pero los paquetes de salida piden que alguien los mire: no se aprueba solo.
        return {
            "decision": "revision_humana",
            "motivo": (f"Score de extracción {score_extraccion}% >= {UMBRAL_APROBACION_AUTOMATICA}%, pero los paquetes de "
                       "salida no permiten la aprobación automática — " + "; ".join(motivos_paquetes) + "."),
            "score_extraccion": score_extraccion,
            "motivos_paquetes": list(motivos_paquetes),
        }
    if score_extraccion is not None and score_extraccion >= UMBRAL_APROBACION_AUTOMATICA:
        return {
            "decision": "aprobacion_automatica",
            "motivo": f"Score de extracción {score_extraccion}% >= {UMBRAL_APROBACION_AUTOMATICA}% y sin coincidencias de compliance.",
            "score_extraccion": score_extraccion,
        }
    return {
        "decision": "revision_humana",
        "motivo": (
            f"Score de extracción {score_extraccion}% por debajo del umbral de {UMBRAL_APROBACION_AUTOMATICA}%."
            if score_extraccion is not None else "No se pudo calcular el score de extracción."
        ),
        "score_extraccion": score_extraccion,
    }


def evaluar_modulo4(resultado_rut, resultado_cc=None, resultado_cb=None, reporte_cruce=None,
                     medio_pago=None, campos_ajustados_manualmente=0, flujo=FLUJO_VINCULACION,
                     motivos_revision_obligatoria=None, motivos_paquetes=None):
    detalle_score = calcular_score_extraccion(
        resultado_rut, resultado_cc, resultado_cb, reporte_cruce, medio_pago,
        campos_ajustados_manualmente, flujo=flujo,
    )
    campos_rut = resultado_rut.get("campos", {})
    nit = (campos_rut.get("nit") or {}).get("valor")
    razon_social = (campos_rut.get("razon_social") or {}).get("valor") or (campos_rut.get("nombre_completo") or {}).get("valor")
    nombres_a_verificar = [razon_social] + [
        rep.get("nombre") for rep in (reporte_cruce or {}).get("representantes_consolidados", [])
    ]
    compliance = evaluar_compliance_simulado(nit, nombres_a_verificar)
    enrutamiento = decidir_enrutamiento(detalle_score.get("score"), compliance, motivos_revision_obligatoria,
                                        motivos_paquetes)

    # La configuración con la que se obtuvo el resultado (T9): origen y hash de los valores efectivos.
    return {"score_extraccion": detalle_score, "compliance": compliance, "enrutamiento": enrutamiento,
            "parametros": dict(PARAMETROS_ORIGEN)}
