# -*- coding: utf-8 -*-
# ARCHIVO GENERADO — no editar a mano.
# Fuente: Modulo2_Extraccion_RUT.ipynb (celdas 60, 62, 64)
# Regenerar con: python scripts/build_src_from_notebook.py

from .parametros import PARAMETROS
import re
import gradio as gr
from datetime import datetime, timedelta
from .rut import extraer_rut, POLITICA_VIGENCIA_RECHAZAR, POLITICA_VIGENCIA_REVISION_OBLIGATORIA
from .camara_comercio import extraer_camara_comercio, cruzar_rut_camara_comercio
from .certificacion_bancaria import extraer_certificacion_bancaria
from .modulo5 import siguiente_codigo_tramite
from .modulo6 import guardar_documento, RUTA_BASE_REPOSITORIO

# =====================================================================
# "ERP simulado" mínimo — solo para demostrar la regla de duplicidad del
# Backoffice (ficha 1.0). El Módulo 5 real (ERP simulado completo) no está
# construido todavía; esto es un placeholder in-memory para este prototipo.
# =====================================================================
MAESTRO_TERCEROS_DEMO = {
    "900150015": {"razon_social": "EMPRESA SINTETICA ALFA S.A.S.", "tipo_persona": "juridica"},
}


# Categorías de exención de Cámara de Comercio (declaración manual, no
# detección automática — no hay documentos reales de la mayoría de estas
# categorías para calibrar una validación). Fuente: Cámara de Comercio de
# Cali, "Excepciones del registro ante las Cámaras de Comercio"
# (https://www.ccc.org.co/sedevirtual/tramites-de-registros-publicos/
# registro-entidades-sin-animo-de-lucro/tramites/excepciones-del-registro-
# ante-las-camaras-de-comercio/), más la categoría de Superintendencia
# Financiera confirmada con el documento real de la Empresa D (sección 14.8,
# hallazgo 7) — esa exención viene del Estatuto Orgánico del Sistema
# Financiero, no de la ley de entidades sin ánimo de lucro, así que es una
# categoría aparte de la lista de la CCC.
CATEGORIAS_EXENCION_CC = [
    "Entidad vigilada por la Superintendencia Financiera (bancos, compañías de financiamiento, etc.)",
    "Institución de educación superior o formal/no formal (Ley 115 de 1994)",
    "Iglesia, confesión o denominación religiosa",
    "Entidad regulada por la Ley 100 de Seguridad Social",
    "Sindicato o asociación de trabajadores/empleadores",
    "Partido o movimiento político",
    "Entidad privada del sector salud (Ley 100 de 1993)",
    "Asociación de gestión colectiva de derechos de autor (Ley 44 de 1993)",
    "Establecimiento de beneficencia/instrucción pública oficial, corporación o fundación creada por ley",
    "Propiedad horizontal",
    "Caja de compensación familiar (Ley 21 de 1982)",
    "Cabildo indígena (Ley 89 de 1890)",
    "Entidad del Sistema Nacional del Deporte",
    "Organización gremial de pensionados (Ley 43 de 1984)",
    "Casa cárcel (Ley 65 de 1993)",
    "Otra persona jurídica con régimen legal específico (especificar en justificación)",
]
TRAMITES = {}
VIGENCIA_ENLACE_DIAS = PARAMETROS["enlace_invitacion_dias"]

# =====================================================================
# FLUJOS DE TRÁMITE (ficha 1.8) -- todo valor de negocio por flujo vive aquí, en catálogos, no
# repetido dentro de la lógica (ficha, principio 0.2). Agregar un flujo nuevo es agregar una
# entrada en cada diccionario, no tocar las funciones.
# =====================================================================
FLUJO_VINCULACION = "VINCULACION_PROVEEDOR"
FLUJO_GESTION_INTERNA = "GESTION_INTERNA"
FLUJOS = {
    FLUJO_VINCULACION: "Vinculación de proveedor (el proveedor carga por enlace de invitación)",
    FLUJO_GESTION_INTERNA: "Gestión interna — proveedor exento (carga el solicitante interno)",
}

# Qué hace cada flujo con un documento vencido: RECHAZAR (el trámite se detiene) o
# REVISION_OBLIGATORIA (se extraen los datos, el trámite avanza, pero nunca va a aprobación
# automática). Decisión del usuario (3 de octubre de 2026): en NINGÚN flujo se acepta un
# documento vencido (RUT, Cámara de Comercio o certificación bancaria), así que ambos flujos
# rechazan. REVISION_OBLIGATORIA queda disponible como opción de configuración, sin uso hoy.
POLITICA_VIGENCIA_POR_FLUJO = {
    FLUJO_VINCULACION: POLITICA_VIGENCIA_RECHAZAR,
    FLUJO_GESTION_INTERNA: POLITICA_VIGENCIA_RECHAZAR,
}

# Documentos exigibles por flujo y tipo de persona. None = el flujo usa la matriz original de
# la sección 1.1 (depende del medio de pago y de la exención), que sigue en el código existente.
DOCUMENTOS_POR_FLUJO = {
    FLUJO_VINCULACION: None,
    FLUJO_GESTION_INTERNA: {
        "natural": ("rut",),
        "juridica": ("rut", "camara_comercio"),
    },
}

# Medios de pago por flujo (cada flujo conserva su propio catálogo). En vinculación la tarjeta
# se precisó como "tarjeta de crédito"; en gestión interna son débito, crédito, link de pago o,
# si así se negoció con el proveedor, transferencia bancaria (que exige certificación bancaria).
MEDIOS_PAGO_POR_FLUJO = {
    FLUJO_VINCULACION: [("Transferencia bancaria", "transferencia"), ("Tarjeta de crédito", "tarjeta")],
    FLUJO_GESTION_INTERNA: [
        ("Tarjeta débito", "tarjeta_debito"),
        ("Tarjeta crédito", "tarjeta_credito"),
        ("Link de pago", "link_pago"),
        ("Transferencia bancaria", "transferencia"),
    ],
}

# Regla de pago por monto (configurable, sin valor por defecto). El medio de pago depende de lo
# negociado con el proveedor y del monto, y esa regla no está definida todavía: queda como
# parámetro por flujo y no como número dentro del código. `monto_minimo_transferencia` es el valor
# (en pesos) desde el cual el pago debe hacerse por transferencia, lo que exige certificación
# bancaria. None = sin regla por monto: vale el medio de pago que se haya pactado.
# El umbral puede darse en pesos (`monto_minimo_transferencia`) o en UVT (`monto_minimo_transferencia_uvt`, que
# se convierte con la UVT del año del trámite); si hay ambos, manda el de pesos.
REGLA_PAGO_POR_MONTO = {
    FLUJO_VINCULACION: {"monto_minimo_transferencia": None, "monto_minimo_transferencia_uvt": None},
    FLUJO_GESTION_INTERNA: {"monto_minimo_transferencia": None, "monto_minimo_transferencia_uvt": None},
}

# UVT (Unidad de Valor Tributario): medida de valor que la DIAN fija cada año en desarrollo del art. 868 del
# Estatuto Tributario, con base en la variación del IPC de ingresos medios certificada por el DANE. Solo se
# registran los años verificados contra la resolución oficial; para otro año se agrega el valor, no se estima.
UVT_POR_ANIO = {
    2026: {"valor": 52374, "fuente": "DIAN, Resolución 000238 del 15 de diciembre de 2025"},
}


def valor_uvt(anio):
    """Valor de la UVT en pesos para un año; falla en voz alta si ese año no se ha registrado."""
    if anio not in UVT_POR_ANIO:
        raise ValueError(f"No hay un valor de UVT verificado para {anio}: agréguelo a UVT_POR_ANIO desde la "
                         "resolución de la DIAN.")
    return UVT_POR_ANIO[anio]["valor"]


def pesos_a_uvt(pesos, anio):
    return pesos / valor_uvt(anio)


def uvt_a_pesos(uvt, anio):
    return uvt * valor_uvt(anio)


def transferencia_obligatoria_por_monto(tramite):
    """True solo si hay un umbral configurado, el trámite tiene monto estimado y lo alcanza."""
    regla = REGLA_PAGO_POR_MONTO.get(tramite.get("flujo", FLUJO_VINCULACION)) or {}
    monto = tramite.get("monto_estimado")
    umbral = regla.get("monto_minimo_transferencia")
    if umbral is None and regla.get("monto_minimo_transferencia_uvt") is not None and monto is not None:
        fecha = tramite.get("fecha_creacion") or datetime.now()
        umbral = uvt_a_pesos(regla["monto_minimo_transferencia_uvt"], fecha.year)
    return umbral is not None and monto is not None and monto >= umbral


# =====================================================================
# MATRIZ DE REGLAS DE NEGOCIO TRIBUTARIO (casilla 53 del RUT)
# =====================================================================
# Cada regla evalúa los códigos de responsabilidad del RUT según el tipo de persona. Se contrastó con el
# catálogo oficial de la DIAN ("Instructivo de Calidad del RUT", IN-CAC-0237 versión 3, sección 31) y
# NO con una lista de memoria. 'respaldo' indica qué tan sólida es la regla:
#   explicito        -> el instructivo lo dice con esas palabras.
#   definicional     -> se deduce de la definición oficial de los códigos.
#   implicito        -> se infiere del instructivo; falta validación de contabilidad.
#   parcial          -> el instructivo lo respalda solo en parte (hay casos legítimos que la incumplen).
#   propuesta_usuario-> propuesta de la matriz de trabajo, sin respaldo localizado en el instructivo.
# Todas las reglas están pendientes de validación por contabilidad e impuestos.
#
# BLOQUEO: combinación imposible según la DIAN; el trámite no se puede enviar (o, si la acción
# configurada es otra, va a revisión). ALERTA: combinación atípica pero posible; va a contabilidad.
SEVERIDAD_BLOQUEO = "BLOQUEO"
SEVERIDAD_ALERTA = "ALERTA"
ACCION_RECHAZAR = "RECHAZAR"
ACCION_REVISION = "REVISION_OBLIGATORIA"
# Qué hace el sistema con cada severidad; configurable, no fijo en la lógica (principio 0.2).
ACCION_TRIBUTARIA_POR_SEVERIDAD = {SEVERIDAD_BLOQUEO: ACCION_RECHAZAR, SEVERIDAD_ALERTA: ACCION_REVISION}

REGLAS_TRIBUTARIAS = (
    {"id": "RT-01", "tipo": "excluyentes", "codigos": ("05", "47"), "severidad": SEVERIDAD_BLOQUEO,
     "respaldo": "explicito",
     "mensaje": "Choque de responsabilidades: un contribuyente no puede ser a la vez del Régimen Ordinario (05) "
                "y del Régimen Simple (47).",
     "fuente": "IN-CAC-0237 v3, código 47: \"La responsabilidad 47 es excluyente con la 5\"."},
    {"id": "RT-02", "tipo": "excluyentes", "codigos": ("48", "49"), "severidad": SEVERIDAD_BLOQUEO,
     "respaldo": "definicional",
     "mensaje": "Choque de responsabilidades de IVA: 48 (responsable) y 49 (no responsable) no pueden coexistir.",
     "fuente": "IN-CAC-0237 v3, códigos 48 y 49: el 49 es el sujeto que la ley no considera responsable del IVA."},
    {"id": "RT-03", "tipo": "solo_persona", "codigo": "49", "persona": "natural", "severidad": SEVERIDAD_BLOQUEO,
     "respaldo": "explicito",
     "mensaje": "El código 49 (No responsable de IVA) corresponde a personas naturales. Una persona jurídica no "
                "responsable de IVA se registra con el 53 solo dentro del Régimen Simple, o sin código de IVA.",
     "fuente": "IN-CAC-0237 v3, código 49: \"Son Personas naturales que, a pesar de vender productos o servicios "
               "gravados con el IVA, la Ley no los considera responsables\"; código 53."},
    {"id": "RT-04", "tipo": "solo_persona", "codigo": "04", "persona": "juridica", "severidad": SEVERIDAD_BLOQUEO,
     "respaldo": "implicito",
     "mensaje": "Una persona natural no puede pertenecer al Régimen Tributario Especial (04), que es de entidades "
                "(sin ánimo de lucro y del sector solidario).",
     "fuente": "IN-CAC-0237 v3, código 4: el régimen especial corresponde a un grupo de entidades; las ESAL son "
               "personas jurídicas."},
    {"id": "RT-05", "tipo": "solo_persona", "codigo": "53", "persona": "juridica", "severidad": SEVERIDAD_BLOQUEO,
     "respaldo": "explicito",
     "mensaje": "El código 53 (Persona jurídica no responsable de IVA) solo aplica a personas jurídicas.",
     "fuente": "IN-CAC-0237 v3, código 53."},
    {"id": "RT-06", "tipo": "requiere_con", "codigo": "53", "requiere": "47", "severidad": SEVERIDAD_ALERTA,
     "respaldo": "implicito",
     "mensaje": "El código 53 solo se permite dentro del Régimen Simple y falta el código 47.",
     "fuente": "IN-CAC-0237 v3, código 53: personas jurídicas contribuyentes del Régimen Simple."},
    {"id": "RT-07", "tipo": "excluyentes", "codigos": ("04", "05"), "severidad": SEVERIDAD_ALERTA,
     "respaldo": "implicito",
     "mensaje": "Los códigos 04 (Régimen Especial) y 05 (Régimen Ordinario) aparecen juntos; una entidad se "
                "inscribe con el 05 y pasa al 04 por actualización de oficio tras su calificación.",
     "fuente": "IN-CAC-0237 v3, código 4: se registra el código 5 y solo se actualiza con el 4 una vez surta "
               "el proceso de calificación."},
    {"id": "RT-08", "tipo": "excluyentes", "codigos": ("04", "47"), "severidad": SEVERIDAD_ALERTA,
     "respaldo": "propuesta_usuario",
     "mensaje": "Los códigos 04 (Régimen Especial) y 47 (Régimen Simple) aparecen juntos; se proponen como "
                "regímenes de renta excluyentes (por validar con contabilidad).",
     "fuente": "Propuesta de la matriz de trabajo; no se localizó una regla explícita en el instructivo."},
    {"id": "RT-09", "tipo": "requiere_codigo", "persona": "juridica", "codigo": "42", "severidad": SEVERIDAD_ALERTA,
     "respaldo": "parcial",
     "mensaje": "Persona jurídica sin el código 42 (Obligado a llevar contabilidad): verificar con contabilidad.",
     "fuente": "IN-CAC-0237 v3, código 42: la obligación recae en todo comerciante, pero la responsabilidad se "
               "registra a solicitud del usuario, de modo que su ausencia puede ser una omisión."},
    {"id": "RT-10", "tipo": "requiere_codigo", "persona": "juridica", "codigo": "07", "severidad": SEVERIDAD_ALERTA,
     "respaldo": "parcial",
     "mensaje": "Persona jurídica sin el código 07 (Retención en la fuente a título de renta): verificar con "
                "contabilidad si le corresponde actuar como agente de retención.",
     "fuente": "IN-CAC-0237 v3, código 7: es propia de quienes, por sus funciones, deben retener por disposición "
               "legal; no todas las personas jurídicas la tienen."},
    {"id": "RT-11", "tipo": "no_persona", "codigo": "15", "persona": "natural", "severidad": SEVERIDAD_ALERTA,
     "respaldo": "propuesta_usuario",
     "mensaje": "Persona natural con el código 15 (Autorretenedor): es una calidad que la DIAN otorga por acto "
                "administrativo y es poco frecuente en personas naturales; verificar con contabilidad.",
     "fuente": "IN-CAC-0237 v3, código 15: se otorga por resolución o decreto; el instructivo no la restringe "
               "a personas jurídicas."},
)

# Medio por el que se obtuvo la autorización del titular (Ley 1581 de 2012, art. 9) -- la declara
# el solicitante interno al cerrar un trámite de gestión interna.
CATALOGO_MEDIO_AUTORIZACION = {
    "contrato": "Contrato",
    "orden_servicio": "Orden de servicio",
    "formato_firmado": "Formato de autorización firmado",
    "otro": "Otro (especificar)",
}


def politica_vigencia_del_tramite(tramite):
    # Un flujo desconocido cae en la política más estricta: ante la duda, se rechaza.
    return POLITICA_VIGENCIA_POR_FLUJO.get(tramite.get("flujo", FLUJO_VINCULACION), POLITICA_VIGENCIA_RECHAZAR)


def _llamar_extractor(extractor, ruta, tramite):
    """Llama al extractor con la política de vigencia del flujo y la fecha de carga registrada en el trámite.

    La vigencia se evalúa contra esa fecha y no contra el reloj, para que el mismo trámite dé el mismo resultado
    el día que se vuelva a evaluar. Un extractor que no acepta fecha_referencia se llama como antes."""
    import inspect
    kwargs = dict(_kwargs_politica_vigencia(tramite))
    fecha = tramite.get("t_primer_documento")
    if fecha is not None:
        parametros = inspect.signature(extractor).parameters
        if "fecha_referencia" in parametros:
            kwargs["fecha_referencia"] = fecha
    return extractor(ruta, **kwargs)


def _kwargs_politica_vigencia(tramite):
    # En vinculación (política por defecto) los extractores se llaman exactamente como antes.
    politica = politica_vigencia_del_tramite(tramite)
    return {} if politica == POLITICA_VIGENCIA_RECHAZAR else {"politica_vigencia": politica}


def _nuevo_codigo_tramite():
    # El consecutivo vive en SQLite (Módulo 5), no en memoria: ver siguiente_codigo_tramite.
    return siguiente_codigo_tramite()


# =====================================================================
# BACKOFFICE — 1.0 registro inicial + 1.0.1 correo de invitación (simulado)
# =====================================================================

def generar_invitacion(nit, tipo_persona, razon_social_ref, tipo_relacion, correo_destino,
                       flujo=FLUJO_VINCULACION, solicitante=None, monto_estimado=None):
    nit = (nit or "").strip()
    if flujo not in FLUJOS:
        return f"⚠️ Flujo de trámite no reconocido: {flujo!r}.", ""
    if monto_estimado is not None and (
            isinstance(monto_estimado, bool) or not isinstance(monto_estimado, (int, float)) or monto_estimado < 0):
        return "⚠️ El valor estimado de contratación debe ser un número mayor o igual a cero.", ""
    es_interno = flujo == FLUJO_GESTION_INTERNA
    solicitante = (solicitante or "").strip() or None
    if es_interno:
        if not nit or not tipo_persona or not solicitante:
            return "⚠️ Faltan datos obligatorios: NIT, tipo de persona y nombre del solicitante interno.", ""
    elif not nit or not tipo_persona or not correo_destino:
        return "⚠️ Faltan datos obligatorios: NIT, tipo de persona y correo de destino.", ""

    ya_existe = nit in MAESTRO_TERCEROS_DEMO
    tipo_tramite = "actualizacion" if ya_existe else "creacion"

    codigo = _nuevo_codigo_tramite()
    ahora = datetime.now()
    TRAMITES[codigo] = {
        "codigo": codigo,
        "nit_esperado": nit,
        "tipo_persona_esperado": tipo_persona,
        "razon_social_referencia": razon_social_ref,
        "tipo_relacion": tipo_relacion,
        "flujo": flujo,
        "monto_estimado": monto_estimado,
        "solicitante_interno": solicitante,
        # En gestión interna no hay enlace ni correo de invitación: el solicitante carga directo.
        "correo_destino": None if es_interno else correo_destino,
        "tipo_tramite": tipo_tramite,
        "fecha_creacion": ahora,
        "fecha_expiracion": None if es_interno else ahora + timedelta(days=VIGENCIA_ENLACE_DIAS),
        "estado": "pendiente",
        "consentimiento": None,
        "rut_resultado": None,
        "cc_resultado": None,
        "cruce_rut_cc": None,
        "medio_pago": None,
        "cert_bancaria_resultado": None,
        "cierre": None,
    }

    aviso_duplicidad = (
        f"⚠️ El NIT {nit} ya existe en el maestro de terceros "
        f"(\"{MAESTRO_TERCEROS_DEMO[nit]['razon_social']}\") — se genera como **actualización**, "
        "no como creación."
        if ya_existe else
        "✅ NIT nuevo — se genera como **creación**."
    )

    if es_interno:
        resumen = (
            f"### {aviso_duplicidad}\n\n"
            f"**Flujo:** gestión interna (proveedor exento) — solicitante: **{solicitante}**\n\n"
            f"**Código de trámite generado:** `{codigo}`\n\n"
            "No se genera correo de invitación: el solicitante interno carga los documentos en la "
            "pestaña **Portal del proveedor** usando este código."
        )
        return resumen, ""

    asunto = (
        f"{'Actualización' if ya_existe else 'Vinculación'} de datos — [Nombre Empresa]"
    )
    cuerpo = (
        f"Estimado(a) {razon_social_ref or '(nombre no indicado)'},\n\n"
        f"Su empresa fue registrada para un proceso de "
        f"{'actualización' if ya_existe else 'vinculación'} de datos como {tipo_relacion}.\n"
        f"Para completarlo necesitará cargar su RUT"
        + (", Cámara de Comercio" if tipo_persona == "juridica" else " (y opcionalmente Cámara de Comercio)")
        + " y, según el medio de pago elegido, su certificación bancaria.\n\n"
        f"Este enlace vence en {VIGENCIA_ENLACE_DIAS} días "
        f"({TRAMITES[codigo]['fecha_expiracion'].strftime('%d-%m-%Y')}).\n\n"
        f"Código de trámite: {codigo}\n"
        f"Enlace: https://portal-terceros.demo/tramite/{codigo}  (simulado)\n"
    )

    correo_md = (
        f"**[CORREO SIMULADO — no se envió nada realmente]**\n\n"
        f"**Para:** {correo_destino}\n"
        f"**Asunto:** {asunto}\n\n"
        f"```\n{cuerpo}\n```"
    )

    resumen = (
        f"### {aviso_duplicidad}\n\n"
        f"**Código de trámite generado:** `{codigo}`\n\n"
        f"Cópialo en la pestaña **Portal del proveedor** para simular la apertura del enlace."
    )
    return resumen, correo_md

# =====================================================================
# PORTAL DEL PROVEEDOR — fases 1-6 (ficha, sección 1)
# =====================================================================

def _fmt_campos(campos):
    if not campos:
        return "_(sin campos)_"
    filas = [f"| Campo | Categoría | Valor | Confianza |", "|---|---|---|---|"]
    for nombre, info in campos.items():
        filas.append(f"| {nombre} | {info.get('categoria')} | {info.get('valor')} | {info.get('confianza')} |")
    return "\n".join(filas)


def abrir_tramite(codigo):
    codigo = (codigo or "").strip()
    tramite = TRAMITES.get(codigo)
    if not tramite:
        return (codigo, f"❌ No existe ningún trámite con el código `{codigo}`.",
                gr.update(visible=False))
    if tramite.get("fecha_expiracion") and datetime.now() > tramite["fecha_expiracion"]:
        return (codigo, f"❌ El enlace del trámite `{codigo}` **expiró** el "
                f"{tramite['fecha_expiracion'].strftime('%d-%m-%Y')}. Debe reenviarse desde el Backoffice.",
                gr.update(visible=False))
    vencimiento = (
        f"vence el {tramite['fecha_expiracion'].strftime('%d-%m-%Y')}."
        if tramite.get("fecha_expiracion") else "gestión interna (sin enlace de invitación)."
    )
    info = (
        f"✅ Trámite `{codigo}` abierto — tipo: **{tramite['tipo_tramite']}**, "
        f"persona esperada: **{tramite['tipo_persona_esperado']}**, {vencimiento}"
    )
    return codigo, info, gr.update(visible=True)


def abrir_tramite_ui(codigo):
    """
    Envoltorio de abrir_tramite para la interfaz (ficha 1.8): en gestión interna no hay
    consentimiento del proveedor (Fase 1), así que se salta directo a la carga del RUT, cambia
    el catálogo de medios de pago y se muestra la declaración de autorización en el cierre.
    abrir_tramite conserva su retorno original para el flujo de vinculación.
    """
    codigo, info, _ = abrir_tramite(codigo)
    tramite = TRAMITES.get(codigo)
    abierto = info.startswith("✅")
    es_interno = bool(abierto and tramite.get("flujo") == FLUJO_GESTION_INTERNA)
    flujo = tramite.get("flujo", FLUJO_VINCULACION) if tramite else FLUJO_VINCULACION
    return (
        codigo, info,
        gr.update(visible=abierto and not es_interno),  # Fase 1: consentimiento (solo vinculación)
        gr.update(visible=es_interno),                  # Fase 2: RUT, directo en gestión interna
        gr.update(choices=MEDIOS_PAGO_POR_FLUJO[flujo], value=None),
        gr.update(visible=es_interno),                  # declaración de autorización (cierre)
    )


def aceptar_consentimiento(codigo, acepta):
    tramite = TRAMITES.get(codigo)
    if not tramite:
        return "❌ Trámite no encontrado.", gr.update(visible=False)
    if not acepta:
        return "⚠️ Debe aceptar la política de tratamiento de datos personales para continuar.", gr.update(visible=False)
    tramite["consentimiento"] = {"aceptado": True, "timestamp": datetime.now()}
    return (f"✅ Consentimiento registrado ({tramite['consentimiento']['timestamp'].strftime('%d-%m-%Y %H:%M:%S')}).",
            gr.update(visible=True))


def cargar_rut(codigo, archivo):
    tramite = TRAMITES.get(codigo)
    if not tramite:
        return "❌ Trámite no encontrado.", gr.update(visible=False)
    if archivo is None:
        return "⚠️ Debe cargar un archivo PDF de RUT.", gr.update(visible=False)

    ruta_archivo = archivo.name if hasattr(archivo, "name") else archivo
    # Para la medición del OE4: marca de tiempo de la carga del primer documento del trámite.
    tramite.setdefault("t_primer_documento", datetime.now())
    resultado = _llamar_extractor(extraer_rut, ruta_archivo, tramite)
    tramite["rut_resultado"] = resultado
    # Nombre provisional: el archivo temporal de Gradio, con un nombre arbitrario que no
    # sobrevive más allá de esta sesión. Se reemplaza abajo por la copia en el repositorio
    # (Módulo 6) en cuanto se archiva -- el renombrado ocurre aquí, en el momento de la
    # carga, no después: así la trazabilidad (ERP, pestaña de revisión manual) nunca termina
    # apuntando a un nombre de archivo arbitrario, siempre al nombre estándar y versionado.
    tramite["rut_archivo_ruta"] = ruta_archivo

    # Archivar el original en el repositorio documental (Módulo 6) -- se guarda pase o no
    # la validación, porque auditoría también necesita poder verificar un documento que se
    # cargó y fue rechazado (ej. un RUT vencido), no solo los que quedaron aceptados. Para
    # compliance, conservar el histórico es lo correcto -- el documento viejo es evidencia
    # de qué se validó en su momento, por eso guardar_documento nunca sobrescribe una
    # versión anterior (ver siguiente_version_documento, Módulo 6). Solo se omite archivar
    # si ni siquiera se pudo identificar el NIT (no hay bajo qué carpeta archivarlo).
    nit_para_repo = (resultado.get("campos", {}).get("nit") or {}).get("valor")
    if nit_para_repo:
        archivado = guardar_documento(RUTA_BASE_REPOSITORIO, nit_para_repo, codigo, "rut", ruta_archivo)
        if archivado.get("valido"):
            tramite["rut_archivo_ruta"] = archivado["ruta"]

    # Cualquier estado que no sea una extracción normal se trata como
    # bloqueante: además del bloqueo por contraseña y el error técnico, un
    # documento de otro país, que no parece un RUT colombiano, o con
    # confianza de OCR insuficiente NO debe dejar avanzar a la siguiente
    # fase (hueco real: antes solo se revisaban BLOQUEADO/ERROR, y estos
    # otros estados dejaban pasar el trámite silenciosamente).
    if resultado.get("estado") in ("BLOQUEADO", "ERROR", "DOCUMENTO_NO_VALIDO",
                                     "PAIS_NO_SOPORTADO", "OCR_BAJA_CONFIANZA", "RECHAZADO"):
        return f"❌ {resultado.get('mensaje_usuario', resultado.get('estado'))}", gr.update(visible=False)

    tipo_extraido = resultado.get("tipo_persona")
    aviso_tipo = ""
    if tipo_extraido and tipo_extraido != tramite["tipo_persona_esperado"]:
        aviso_tipo = (
            f"\n\n⚠️ **Discrepancia:** el Backoffice registró tipo de persona "
            f"**{tramite['tipo_persona_esperado']}**, pero el RUT dice **{tipo_extraido}** — "
            "queda marcado para revisión."
        )

    vigencia = resultado.get("vigencia") or {}
    aviso_vigencia = ""
    if vigencia.get("vigente") is False and politica_vigencia_del_tramite(tramite) == POLITICA_VIGENCIA_REVISION_OBLIGATORIA:
        aviso_vigencia = (
            f"\n\n⚠️ **RUT vencido:** {vigencia.get('dias_transcurridos')} días desde su generación "
            f"(máximo {vigencia.get('limite_dias')}) — el trámite continúa, pero queda en "
            "**revisión humana obligatoria**."
        )
    elif vigencia.get("vigente") is False:
        aviso_vigencia = (
            f"\n\n❌ **RUT vencido:** {vigencia.get('dias_transcurridos')} días desde su generación "
            f"(máximo {vigencia.get('limite_dias')}) — debe reponerse, no se puede continuar con este documento."
        )
    elif vigencia.get("vigente") is None and vigencia.get("motivo"):
        aviso_vigencia = f"\n\n⚠️ {vigencia['motivo']}"

    bloqueante = aviso_vigencia.startswith("\n\n❌")
    resumen = (
        f"**Fuente:** {resultado.get('estado')} ({resultado.get('num_hojas', 1)} hoja(s))\n\n"
        f"{_fmt_campos(resultado.get('campos', {}))}"
        f"{aviso_tipo}{aviso_vigencia}"
    )
    siguiente_visible = not bloqueante
    return resumen, gr.update(visible=siguiente_visible)


def cargar_camara_comercio(codigo, archivo):
    tramite = TRAMITES.get(codigo)
    if not tramite:
        return "❌ Trámite no encontrado.", gr.update(visible=False)
    if archivo is None:
        return "⚠️ Debe cargar un archivo PDF de Cámara de Comercio.", gr.update(visible=False)

    matriz_flujo = DOCUMENTOS_POR_FLUJO.get(tramite.get("flujo", FLUJO_VINCULACION))
    if matriz_flujo is not None and "camara_comercio" not in documentos_exigibles(tramite):
        # No se procesa ni se archiva un documento que el flujo no exige (ficha 1.8).
        return ("➡️ La Cámara de Comercio no aplica para persona natural en gestión interna: "
                "se ignora el archivo cargado.", gr.update(visible=True))

    ruta_archivo = archivo.name if hasattr(archivo, "name") else archivo
    tramite.setdefault("t_primer_documento", datetime.now())
    resultado = _llamar_extractor(extraer_camara_comercio, ruta_archivo, tramite)
    tramite["cc_resultado"] = resultado
    tramite["cc_archivo_ruta"] = ruta_archivo  # provisional -- ver nota en cargar_rut

    nit_para_repo = ((tramite.get("rut_resultado") or {}).get("campos", {}).get("nit") or {}).get("valor")
    if nit_para_repo:
        archivado = guardar_documento(RUTA_BASE_REPOSITORIO, nit_para_repo, codigo, "camara_comercio", ruta_archivo)
        if archivado.get("valido"):
            tramite["cc_archivo_ruta"] = archivado["ruta"]

    if resultado.get("estado") in ("BLOQUEADO", "ERROR", "RECHAZADO", "PENDIENTE_OCR", "DOCUMENTO_NO_VALIDO", "PAIS_NO_SOPORTADO"):
        return f"❌ {resultado.get('mensaje_usuario', resultado.get('estado'))}", gr.update(visible=False)

    cruce = cruzar_rut_camara_comercio(tramite["rut_resultado"], resultado)
    tramite["cruce_rut_cc"] = cruce
    if cruce.get("coincide") is False:
        return f"❌ {cruce['mensaje_usuario']}", gr.update(visible=False)

    resumen = (
        f"✅ NIT coincide con el RUT ({cruce.get('nit_rut')}).\n\n"
        f"{_fmt_campos(resultado.get('campos', {}))}\n\n"
        f"**Representantes:** {resultado.get('representantes')}\n\n"
        f"**Revisores fiscales:** {resultado.get('revisores_fiscales')}"
    )
    if resultado.get("revision_humana_obligatoria"):
        resumen += (
            "\n\n⚠️ **Documento vencido o con renovación atrasada:** el trámite continúa, pero "
            "queda en **revisión humana obligatoria**."
        )
    return resumen, gr.update(visible=True)


def omitir_camara_comercio(codigo):
    tramite = TRAMITES.get(codigo)
    if tramite and tramite["tipo_persona_esperado"] == "juridica":
        return "❌ Cámara de Comercio es obligatoria para persona jurídica — no se puede omitir.", gr.update(visible=False)
    if tramite:
        tramite["cc_resultado"] = None
    return "➡️ Cámara de Comercio omitida (opcional para persona natural).", gr.update(visible=True)


def declarar_exencion_camara_comercio(codigo, categoria, justificacion):
    """
    Excepciones reales del registro ante Cámara de Comercio (sección 16.1,
    CATEGORIAS_EXENCION_CC) — declaración manual del proveedor, NUNCA
    auto-aprobada: no hay forma de validar automáticamente que la
    categoría declarada sea cierta sin el documento equivalente de la
    entidad reguladora correspondiente (Ministerio de Educación,
    Superintendencia Financiera, etc.), que no está calibrado para la
    mayoría de estas categorías (ver limitaciones, sección 14.8). Por eso
    queda marcada explícitamente para revisión humana obligatoria antes
    de aprobar el trámite — no reemplaza la carga del documento cuando sí
    se puede conseguir.
    """
    tramite = TRAMITES.get(codigo)
    if not tramite:
        return "❌ Trámite no encontrado.", gr.update(visible=False)
    if tramite["tipo_persona_esperado"] != "juridica":
        return ("❌ La exención de Cámara de Comercio solo aplica a persona jurídica — para "
                "persona natural ya es opcional, use el botón \"Omitir\".", gr.update(visible=False))
    if not categoria:
        return "⚠️ Debe seleccionar una categoría de exención.", gr.update(visible=False)

    tramite["cc_resultado"] = None
    tramite["cc_exencion"] = {
        "declarada": True,
        "categoria": categoria,
        "justificacion": justificacion or None,
        "revision_humana_obligatoria": True,
        "timestamp": datetime.now(),
    }
    return (
        f"⚠️ Exención declarada: **{categoria}**. Cámara de Comercio omitida, pero el trámite "
        "queda marcado para **revisión humana obligatoria** antes de aprobarse — esta "
        "declaración no se valida automáticamente.",
        gr.update(visible=True),
    )


def seleccionar_medio_pago(codigo, medio):
    tramite = TRAMITES.get(codigo)
    if not tramite:
        return "❌ Trámite no encontrado.", gr.update(visible=False), gr.update(visible=False)
    es_interno = tramite.get("flujo") == FLUJO_GESTION_INTERNA
    if es_interno:
        valores_validos = [valor for _, valor in MEDIOS_PAGO_POR_FLUJO[FLUJO_GESTION_INTERNA]]
        if medio not in valores_validos:
            return ("⚠️ Seleccione un medio de pago válido para gestión interna.",
                    gr.update(visible=False), gr.update(visible=False))
    if transferencia_obligatoria_por_monto(tramite) and medio != "transferencia":
        return ("⚠️ Por el monto del trámite, la regla configurada exige pagar por transferencia bancaria.",
                gr.update(visible=False), gr.update(visible=False))
    tramite["medio_pago"] = medio
    if medio == "transferencia":
        return ("➡️ Debe cargar la certificación bancaria (obligatoria para transferencia).",
                gr.update(visible=True), gr.update(visible=False))
    if es_interno:
        return ("➡️ Medio de pago registrado. Con este medio no se solicita certificación bancaria.",
                gr.update(visible=False), gr.update(visible=True))
    return (
        "➡️ Pago con tarjeta de crédito: válido solo para pagos por link/portal autorizado. "
        "Si ese medio falla, deberá registrarse certificación bancaria como respaldo.",
        gr.update(visible=False), gr.update(visible=True),
    )


def cargar_certificacion_bancaria(codigo, archivo):
    tramite = TRAMITES.get(codigo)
    if not tramite:
        return "❌ Trámite no encontrado.", gr.update(visible=False)
    if archivo is None:
        return "⚠️ Debe cargar un archivo PDF de certificación bancaria.", gr.update(visible=False)
    if tramite.get("flujo") == FLUJO_GESTION_INTERNA and tramite.get("medio_pago") != "transferencia":
        return ("❌ La certificación bancaria no aplica en gestión interna salvo que el pago se pacte "
                "por transferencia: con tarjeta o link de pago no se solicita.", gr.update(visible=False))

    ruta = archivo.name if hasattr(archivo, "name") else archivo
    tramite.setdefault("t_primer_documento", datetime.now())
    resultado = _llamar_extractor(extraer_certificacion_bancaria, ruta, tramite)
    tramite["cert_bancaria_resultado"] = resultado
    tramite["cb_archivo_ruta"] = ruta  # provisional -- ver nota en cargar_rut

    nit_para_repo = ((tramite.get("rut_resultado") or {}).get("campos", {}).get("nit") or {}).get("valor")
    if nit_para_repo:
        archivado = guardar_documento(RUTA_BASE_REPOSITORIO, nit_para_repo, codigo, "certificacion_bancaria", ruta)
        if archivado.get("valido"):
            tramite["cb_archivo_ruta"] = archivado["ruta"]

    if resultado.get("estado") in ("BLOQUEADO", "ERROR", "RECHAZADO", "OCR_BAJA_CONFIANZA", "DOCUMENTO_NO_VALIDO", "PAIS_NO_SOPORTADO"):
        return f"❌ {resultado.get('mensaje_usuario', resultado.get('estado'))}", gr.update(visible=False)

    # Regla de negocio explícita: todos los documentos del trámite deben
    # corresponder al mismo tercero. Igual que el cruce RUT↔Cámara de
    # Comercio (sección 14.5), pero aquí el titular puede venir identificado
    # con NIT o con Cédula según sea persona jurídica o natural.
    nit_rut = ((tramite.get("rut_resultado") or {}).get("campos", {}).get("nit") or {}).get("valor")
    dv_rut = ((tramite.get("rut_resultado") or {}).get("campos", {}).get("dv") or {}).get("valor")
    numero_titular = (resultado.get("campos", {}).get("numero_identificacion_titular") or {}).get("valor")
    # El dígito de verificación (DV) del NIT puede tratarse de 3 formas
    # distintas según el banco emisor — confirmado con los 3 documentos
    # reales de prueba y con casos sintéticos adicionales:
    #   - OMITIRLO: solo el NIT ("800150003") — Bancolombia.
    #   - INCLUIRLO concatenado sin separador ("8001500037" = NIT 800150003
    #     + DV 7) — Itaú. Comparar solo contra el NIT sin DV habría
    #     rechazado por error este caso real y válido.
    #   - SEPARARLO con un delimitador ("800150003-7", "800.150.003-7") —
    #     no visto en las muestras reales todavía, pero ya queda cubierto:
    #     _extraer_nombre_identificacion_cb solo captura dígitos y puntos,
    #     así que el guión corta la captura antes del DV y el resultado
    #     coincide con el caso "omitido".
    variantes_validas_nit_rut = {nit_rut, (nit_rut or "") + (dv_rut or "")}
    if nit_rut and numero_titular and numero_titular not in variantes_validas_nit_rut:
        return (
            f"❌ El titular de la certificación bancaria ({numero_titular}) no coincide con el "
            f"NIT/identificación del RUT ({nit_rut}) — no corresponden al mismo tercero. El "
            "trámite se rechaza; verifique que todos los documentos pertenezcan a la misma "
            "empresa o persona.",
            gr.update(visible=False),
        )

    resumen = f"**Fuente:** {resultado.get('fuente')}"
    if resultado.get("fuente") == "ocr":
        resumen += f" (confianza OCR documento: {resultado.get('confianza_ocr_documento')})"
    resumen += f"\n\n{_fmt_campos(resultado.get('campos', {}))}"
    for a in resultado.get("advertencias", []):
        resumen += f"\n\n⚠️ {a}"
    return resumen, gr.update(visible=True)


def omitir_certificacion_bancaria(codigo):
    tramite = TRAMITES.get(codigo)
    if tramite:
        tramite["cert_bancaria_resultado"] = None
    return "➡️ Certificación bancaria omitida (pago con tarjeta).", gr.update(visible=True)

def tipo_persona_del_tramite(tramite):
    # El tipo que dice el RUT manda; si aún no hay RUT, el que registró el Backoffice.
    return (tramite.get("rut_resultado") or {}).get("tipo_persona") or tramite.get("tipo_persona_esperado")


def documentos_exigibles(tramite):
    """Documentos que el flujo del trámite exige, o None si usa la matriz original (vinculación)."""
    matriz = DOCUMENTOS_POR_FLUJO.get(tramite.get("flujo", FLUJO_VINCULACION))
    if matriz is None:
        return None
    exigibles = matriz["juridica" if tipo_persona_del_tramite(tramite) == "juridica" else "natural"]
    # La certificación bancaria no depende del flujo sino del medio de pago pactado.
    if tramite.get("medio_pago") == "transferencia":
        exigibles = tuple(exigibles) + ("certificacion_bancaria",)
    return exigibles


def evaluar_reglas_tributarias(tipo_persona, codigos, reglas=None):
    """
    Evalúa la matriz de reglas tributarias sobre los códigos de la casilla 53. Devuelve una lista de
    hallazgos {id, severidad, mensaje, respaldo}. Las reglas que exigen un código (RT-09, RT-10) solo se
    evalúan si se extrajo al menos un código: sin ninguno es más probable una falla de extracción que un
    RUT sin responsabilidades, y esa falla ya la recoge la confianza del campo.
    """
    codigos = set(codigos or ())
    hallazgos = []
    for regla in (REGLAS_TRIBUTARIAS if reglas is None else reglas):
        tipo = regla["tipo"]
        if tipo == "excluyentes":
            incumple = all(c in codigos for c in regla["codigos"])
        elif tipo == "solo_persona":
            incumple = regla["codigo"] in codigos and tipo_persona is not None and tipo_persona != regla["persona"]
        elif tipo == "no_persona":
            incumple = regla["codigo"] in codigos and tipo_persona == regla["persona"]
        elif tipo == "requiere_codigo":
            incumple = bool(codigos) and tipo_persona == regla["persona"] and regla["codigo"] not in codigos
        elif tipo == "requiere_con":
            incumple = regla["codigo"] in codigos and regla["requiere"] not in codigos
        else:
            raise ValueError(f"Tipo de regla tributaria desconocido: {tipo!r}")
        if incumple:
            hallazgos.append({"id": regla["id"], "severidad": regla["severidad"],
                              "mensaje": regla["mensaje"], "respaldo": regla["respaldo"]})
    return hallazgos


def hallazgos_tributarios(tramite):
    """Hallazgos de la matriz tributaria para el RUT cargado en el trámite (lista vacía si no hay RUT)."""
    rut_resultado = tramite.get("rut_resultado") or {}
    codigos = [r.get("codigo") for r in rut_resultado.get("responsabilidades", []) if r.get("codigo")]
    return evaluar_reglas_tributarias(tipo_persona_del_tramite(tramite), codigos)


# =====================================================================
# ICA DE BOGOTÁ POR LLAVE CIIU
# =====================================================================
# Tarifas: listado oficial de actividades y tarifas de la Secretaría Distrital de Hacienda de Bogotá
# (Acuerdo 65 de 2002, art. 3, modificado por los Acuerdos 780 de 2020 y 816 de 2021; CIIU Rev. 4 adoptada por
# la Resolución SDH-000265 de 2021). La tabla se genera con scripts/generar_tarifas_ica.py y vive en
# src/idp_terceros/datos/tarifas_ica_bogota.json: no es un valor fijo dentro del código (principio 0.2).
# Límites que conviene tener presentes:
#   - El listado publica tarifas de 2021 a 2024 y su última columna dice "2024 y siguientes": esa tarifa rige
#     para los años posteriores, mientras no cambie la regulación (la página del ICA se verificó el 9 de
#     octubre de 2026).
#   - Escenario: empresa ubicada en Bogotá. Las tarifas están sujetas a cambios en la regulación tributaria de
#     Bogotá y nacional; la tabla se regenera con scripts/generar_tarifas_ica.py cuando se publique otra.
#   - La llave es el CIIU, pero Bogotá desagrega 50 códigos en varios de cinco dígitos (p. ej. 1020 -> 10201,
#     10202) y en 40 de ellos las tarifas difieren: con el CIIU del RUT no basta y el resultado es AMBIGUA.
#   - El impuesto se causa por la actividad que se ejerce en Bogotá; el RUT solo permite inferirlo por la
#     ciudad de su dirección. Fuera de Bogotá, el campo sigue siendo manual.
#   - Solo se consulta la actividad principal del RUT (el prototipo no extrae las secundarias).
CIUDAD_ICA_INTERPRETABLE = "BOGOTA"
ALCANCE_ICA_BOGOTA = "Empresa ubicada en Bogotá"
AVISO_ICA_BOGOTA = ("Tarifas del listado oficial de la Secretaría Distrital de Hacienda de Bogotá (última columna: 2024 y "
                    "siguientes), para una empresa ubicada en Bogotá. Sujetas a cambios en la regulación tributaria de "
                    "Bogotá y nacional.")
_TARIFAS_ICA_BOGOTA = {}  # caché de la tabla


def _cargar_tarifas_ica_bogota():
    """Tabla de actividades y tarifas del ICA de Bogotá (JSON generado desde el listado oficial)."""
    if not _TARIFAS_ICA_BOGOTA:
        import json as _json
        from pathlib import Path as _Path
        # En el cuaderno de Colab (sin repositorio) la tabla viene embebida en una celda; en el repositorio, del JSON.
        embebidas = globals().get("TARIFAS_ICA_BOGOTA_EMBEBIDAS")
        if embebidas:
            _TARIFAS_ICA_BOGOTA.update(embebidas)
            return _TARIFAS_ICA_BOGOTA
        try:
            base = _Path(__file__).resolve().parent / "datos"
        except NameError:  # celda del cuaderno ejecutada desde la raíz del repositorio
            base = _Path("src") / "idp_terceros" / "datos"
        _TARIFAS_ICA_BOGOTA.update(_json.loads((base / "tarifas_ica_bogota.json").read_text(encoding="utf-8")))
    return _TARIFAS_ICA_BOGOTA


def _tarifa_del_anio(tarifas, anio):
    """(tarifa, año usado): la del año pedido, o la del año publicado más cercano anterior."""
    anios = sorted(int(a) for a, t in tarifas.items() if t is not None)
    if not anios:
        return None, None
    anteriores = [a for a in anios if a <= anio]
    usado = anteriores[-1] if anteriores else anios[0]
    return tarifas[str(usado)], usado


def consultar_ica_bogota(codigo_ciiu, anio=None):
    """
    Busca un código CIIU en el listado del ICA de Bogotá. Estados: GRAVADA (con tarifa por mil), NO_GRAVADA
    (actividad no sujeta), AMBIGUA (el CIIU se desagrega en códigos de Bogotá con tarifas distintas),
    NO_ENCONTRADA e INVALIDO. Sin `anio` se usa el último año publicado en el listado.
    """
    datos = _cargar_tarifas_ica_bogota()
    ultimo = datos["fuente"]["ultimo_anio_publicado"]
    anio_pedido = ultimo if anio is None else anio
    digitos = re.sub(r"\D", "", str(codigo_ciiu or ""))
    base = {"codigo_ciiu_consultado": digitos or None, "anio_solicitado": anio_pedido, "advertencias": []}
    if not digitos:
        return {**base, "estado": "INVALIDO", "advertencias": ["No hay un código CIIU para consultar."]}
    clave = str(int(digitos))  # el listado de Bogotá no usa ceros a la izquierda (CIIU 0111 -> "111")

    def _con_tarifa(registro):
        tarifa, usado = _tarifa_del_anio(registro["tarifas"], anio_pedido)
        return tarifa, usado

    rige_en_adelante = datos["fuente"].get("ultimo_anio_rige_en_adelante", False)

    def _avisar_anio(resultado, usado):
        if usado is not None and usado == ultimo and anio_pedido > ultimo and rige_en_adelante:
            resultado["tarifa_rige_en_adelante"] = True  # el listado dice "2024 y siguientes"
        elif usado is not None and usado != anio_pedido:
            resultado["tarifa_de_otro_anio"] = True
            resultado["advertencias"].append(
                f"El listado no publica tarifa para {anio_pedido}: se usa la de {usado}, verificar con contabilidad.")

    if clave in datos["no_gravadas"]:
        return {**base, "estado": "NO_GRAVADA", "codigo_bogota": clave, "tarifa_por_mil": None,
                "descripcion": datos["no_gravadas"][clave]}
    gravadas = datos["gravadas"]
    if clave in gravadas:
        registro = gravadas[clave]
        tarifa, usado = _con_tarifa(registro)
        resultado = {**base, "estado": "GRAVADA", "codigo_bogota": clave, "agrupacion": registro["agrupacion"],
                     "descripcion": registro["descripcion"], "tarifa_por_mil": tarifa, "anio_tarifa": usado}
        _avisar_anio(resultado, usado)
        hijos = sorted(k for k in gravadas if len(clave) == 4 and len(k) == 5 and k.startswith(clave))
        if hijos:
            resultado["advertencias"].append(
                "Este CIIU también tiene códigos desagregados en Bogotá (" + ", ".join(hijos) + "): verificar la "
                "actividad que se ejerce.")
        return resultado
    hijos = sorted(k for k in gravadas if len(clave) == 4 and len(k) == 5 and k.startswith(clave))
    if not hijos:
        return {**base, "estado": "NO_ENCONTRADA",
                "advertencias": ["El código no figura en el listado de actividades del ICA de Bogotá."]}
    candidatos, usados = [], set()
    for k in hijos:
        tarifa, usado = _con_tarifa(gravadas[k])
        usados.add(usado)
        candidatos.append({"codigo_bogota": k, "descripcion": gravadas[k]["descripcion"], "tarifa_por_mil": tarifa})
    tarifas = sorted({c["tarifa_por_mil"] for c in candidatos if c["tarifa_por_mil"] is not None})
    resultado = {**base, "codigo_bogota": None, "candidatos": candidatos, "anio_tarifa": max(usados)}
    _avisar_anio(resultado, max(usados))
    if len(hijos) == 1:
        # El listado solo trae una variante gravada: la otra (p. ej. salud con recursos del sistema de seguridad
        # social) puede ser una actividad no sujeta, así que no se da la tarifa como resuelta.
        resultado.update(estado="AMBIGUA", tarifa_por_mil=None, tarifas_posibles=tarifas)
        resultado["advertencias"].append(
            f"El CIIU se desagrega en Bogotá y el listado solo trae el código {hijos[0]}; la otra variante puede ser "
            "una actividad no sujeta. Verificar la actividad que se ejerce.")
    elif len(tarifas) == 1:
        resultado.update(estado="GRAVADA", tarifa_por_mil=tarifas[0])
        resultado["advertencias"].append(
            f"El CIIU se desagrega en {len(hijos)} códigos de Bogotá con la misma tarifa; no se elige código.")
    else:
        resultado.update(estado="AMBIGUA", tarifa_por_mil=None, tarifas_posibles=tarifas)
        resultado["advertencias"].append(
            f"El CIIU se desagrega en {len(hijos)} códigos de Bogotá con tarifas distintas; el CIIU del RUT no "
            "basta para elegir y debe definirse la actividad.")
    return resultado


def _es_bogota(ciudad):
    import unicodedata
    texto = unicodedata.normalize("NFD", str(ciudad or "")).encode("ascii", "ignore").decode().upper()
    return CIUDAD_ICA_INTERPRETABLE in texto


def interpretar_ica_bogota(tramite, anio=None):
    """
    Interpreta los campos de ICA del formulario (código y tarifa) a partir de la actividad principal del RUT,
    solo si el RUT indica Bogotá. `origen` es "interpretado" cuando el sistema resolvió el campo y "manual"
    cuando debe diligenciarlo una persona. No bloquea ni enruta: lo que no se resuelve sigue como antes.
    """
    rut = tramite.get("rut_resultado") or {}
    if not rut:
        return {"aplica": False, "estado": "SIN_RUT", "origen": "manual", "motivo": "No hay RUT cargado."}
    campos = rut.get("campos", {})
    ciudad = (campos.get("ciudad") or {}).get("valor")
    if not ciudad:
        return {"aplica": False, "estado": "SIN_CIUDAD", "origen": "manual",
                "motivo": "El RUT no trae ciudad: no se puede saber si el ICA es de Bogotá."}
    if not _es_bogota(ciudad):
        return {"aplica": False, "estado": "FUERA_DE_BOGOTA", "ciudad_rut": ciudad, "origen": "manual",
                "motivo": "La dirección del RUT no es de Bogotá: el ICA se diligencia a mano."}
    try:
        resultado = consultar_ica_bogota((campos.get("actividad_principal_codigo") or {}).get("valor"), anio)
    except (OSError, KeyError, ValueError) as error:
        # Sin la tabla no se puede interpretar el ICA, pero eso no debe impedir cerrar el trámite: el campo se
        # diligencia a mano, como cuando el CIIU es ambiguo.
        return {"aplica": True, "actividad": "principal", "ciudad_ica": "Bogotá D.C.", "alcance": ALCANCE_ICA_BOGOTA,
                "aviso": AVISO_ICA_BOGOTA, "estado": "TABLA_NO_DISPONIBLE", "origen": "manual",
                "campos_formulario": None,
                "advertencias": [f"No se pudo cargar la tabla de tarifas del ICA ({type(error).__name__}): "
                                 "el campo se diligencia a mano."]}
    estado = resultado["estado"]
    resuelta = (estado == "GRAVADA" and resultado.get("tarifa_por_mil") is not None) or estado == "NO_GRAVADA"
    interpretacion = {"aplica": True, "actividad": "principal", "ciudad_ica": "Bogotá D.C.",
                      "alcance": ALCANCE_ICA_BOGOTA, "aviso": AVISO_ICA_BOGOTA, **resultado,
                      "origen": "interpretado" if resuelta else "manual", "campos_formulario": None}
    if resuelta:
        interpretacion["campos_formulario"] = {
            "codigo_ica": resultado.get("codigo_bogota"), "tarifa_ica_por_mil": resultado.get("tarifa_por_mil"),
            "ciudad_ica": "Bogotá D.C.",
        }
    return interpretacion


def _hallazgos_con_accion(tramite, accion):
    return [h for h in hallazgos_tributarios(tramite)
            if ACCION_TRIBUTARIA_POR_SEVERIDAD.get(h["severidad"], ACCION_REVISION) == accion]


def motivos_revision_obligatoria(tramite):
    """
    Motivos por los que el trámite NUNCA puede ir a aprobación automática, sin importar el score:
    un documento que la política de vigencia del flujo dejó pasar a revisión (ficha 1.8) o una
    exención de Cámara de Comercio declarada a mano (no se puede validar automáticamente).
    """
    motivos = []
    for etiqueta, clave in (("RUT", "rut_resultado"), ("Cámara de Comercio", "cc_resultado")):
        if (tramite.get(clave) or {}).get("revision_humana_obligatoria"):
            motivos.append(f"{etiqueta}: documento vencido (la política del flujo exige revisión humana)")
    if (tramite.get("cc_exencion") or {}).get("revision_humana_obligatoria"):
        motivos.append("Cámara de Comercio: exención declarada manualmente, no validable automáticamente")
    for h in _hallazgos_con_accion(tramite, ACCION_REVISION):
        motivos.append(f"Contabilidad ({h['id']}): {h['mensaje']}")
    return motivos


def duracion_tramite_segundos(tramite):
    """Segundos entre la carga del primer documento y la decisión final (medición del OE4)."""
    inicio, fin = tramite.get("t_primer_documento"), tramite.get("t_decision_final")
    return round((fin - inicio).total_seconds(), 1) if inicio and fin else None


def construir_payload_tercero(tramite):
    rut = tramite.get("rut_resultado") or {}
    cc = tramite.get("cc_resultado") or {}
    campos_rut = rut.get("campos", {})
    campos_cc = cc.get("campos", {})
    cb = tramite.get("cert_bancaria_resultado") or {}
    campos_cb = cb.get("campos", {})

    def v(campos, nombre):
        return (campos.get(nombre) or {}).get("valor")

    payload_erp = {
        "codigo_tramite": tramite["codigo"],
        "version": 1,
        "nit": v(campos_rut, "nit"),
        "dv": v(campos_rut, "dv"),
        "tipo_persona": rut.get("tipo_persona"),
        "razon_social_o_nombre": v(campos_rut, "razon_social") or v(campos_rut, "nombre_completo"),
        "direccion": v(campos_rut, "direccion_principal"),
        "ciudad": v(campos_rut, "ciudad"),
        "correo_electronico": v(campos_rut, "correo_electronico"),
        "telefono": v(campos_rut, "telefono_1"),
        "actividad_economica_principal_ciiu": v(campos_rut, "actividad_principal_codigo"),
        "banderas_tributarias": rut.get("banderas_tributarias", {}),
        "ica": interpretar_ica_bogota(tramite),
        "tamano_empresa": v(campos_cc, "tamano_empresa"),
        "ingresos_actividad_ordinaria": v(campos_cc, "ingresos_actividad_ordinaria"),
        "medio_pago": tramite.get("medio_pago"),
        "exencion_camara_comercio": tramite.get("cc_exencion"),
        "certificacion_bancaria": {
            "banco": v(campos_cb, "banco"),
            "tipo_cuenta": v(campos_cb, "tipo_cuenta"),
            "numero_cuenta": v(campos_cb, "numero_cuenta"),
            "nombre_titular": v(campos_cb, "nombre_titular"),
            "detalle_completo": cb,
        } if cb else None,
    }
    payload_compliance = {
        "codigo_tramite": tramite["codigo"],
        "nit": payload_erp["nit"],
        "razon_social_o_nombre": payload_erp["razon_social_o_nombre"],
        "representantes_legales_rut": rut.get("representantes", []),
        "representantes_legales_camara_comercio": cc.get("representantes", []),
        "socios_accionistas_rut": rut.get("socios", []),
        "situacion_control_grupo_empresarial": {
            "sociedad_matriz": v(campos_cc, "sociedad_matriz"),
            "domicilio": v(campos_cc, "sociedad_matriz_domicilio"),
        } if v(campos_cc, "sociedad_matriz") else None,
        "responsabilidades_dian": rut.get("responsabilidades", []),
        "nota_compliance": "Consulta a listas restrictivas (SAGRILAFT/OFAC/PEP) simulada — ficha, módulo 0.",
    }
    # Metadatos del trámite: aparte de los datos del tercero (no entran al maestro de terceros),
    # pero sí a la trazabilidad del Módulo 5 -- incluye la autorización de datos (Ley 1581).
    motivos = motivos_revision_obligatoria(tramite)
    payload_metadatos = {
        "codigo_tramite": tramite["codigo"],
        "flujo": tramite.get("flujo", FLUJO_VINCULACION),
        "solicitante_interno": tramite.get("solicitante_interno"),
        "autorizacion_datos": tramite.get("autorizacion_datos"),
        "revision_humana_obligatoria": bool(motivos),
        "motivos_revision_obligatoria": motivos,
        "t_primer_documento": tramite.get("t_primer_documento"),
        "t_decision_final": tramite.get("t_decision_final"),
        "duracion_segundos": duracion_tramite_segundos(tramite),
    }
    return {"erp": payload_erp, "compliance": payload_compliance, "metadatos_tramite": payload_metadatos}


def _documentos_no_aptos_para_envio(tramite):
    """
    Defensa en profundidad (instrucción explícita del usuario): el portal ya oculta la
    fase siguiente cuando un documento viene vencido/rechazado (ver cargar_rut,
    cargar_camara_comercio, cargar_certificacion_bancaria), pero eso es solo control de
    interfaz -- estas funciones son invocables directamente (como ya se probó en esta
    sesión vía gradio_client), así que el cierre del trámite necesita su propia
    verificación: si algún documento quedó marcado RECHAZADO (vencido u otro motivo de
    bloqueo), el formulario diligenciado no debe poder enviarse, sin excepción.

    No basta con mirar `estado` -- se encontró un caso real donde no era confiable: el
    camino OCR de extraer_rut (RUT escaneado) calculaba la vigencia pero no la usaba
    para marcar RECHAZADO, así que un RUT escaneado vencido pasaba esta verificación
    sin ser detectado (ya corregido en extraer_rut_ocr, pero esta función revisa la
    vigencia por su cuenta también, para no volver a depender únicamente de que cada
    extractor nuevo recuerde fijar el estado correctamente).
    """
    problemas = []
    politica = politica_vigencia_del_tramite(tramite)
    for etiqueta, resultado in (
        ("RUT", tramite.get("rut_resultado")),
        ("Cámara de Comercio", tramite.get("cc_resultado")),
        ("certificación bancaria", tramite.get("cert_bancaria_resultado")),
    ):
        if not resultado:
            continue
        if resultado.get("estado") == "RECHAZADO":
            problemas.append(f"{etiqueta}: {resultado.get('mensaje_usuario', 'documento rechazado')}")
        elif (resultado.get("vigencia") or {}).get("vigente") is False and politica == POLITICA_VIGENCIA_RECHAZAR:
            # Con REVISION_OBLIGATORIA (gestión interna) un documento vencido no bloquea el
            # cierre: queda marcado y se resuelve en revisión humana (ficha 1.8).
            problemas.append(f"{etiqueta}: documento vencido (vigencia calculada como no vigente).")

    # Regla que NO se relaja en ningún flujo: RUT y Cámara de Comercio de empresas distintas.
    # La interfaz ya oculta el paso siguiente al detectarlo, pero cerrar_tramite es invocable
    # directamente, así que se verifica también aquí (defensa en profundidad).
    if (tramite.get("cruce_rut_cc") or {}).get("coincide") is False:
        problemas.append("Cámara de Comercio: el NIT no coincide con el del RUT (son empresas distintas).")
    # Matriz tributaria: las combinaciones imposibles de la casilla 53 detienen el envío (la acción por
    # severidad es configurable; con otra acción, estos hallazgos pasan a revisión en vez de bloquear).
    for h in _hallazgos_con_accion(tramite, ACCION_RECHAZAR):
        problemas.append(f"RUT, responsabilidades ({h['id']}): {h['mensaje']}")
    return problemas


def _documentos_faltantes_para_cierre(tramite):
    """Documentos que el flujo exige y aún no están cargados (solo aplica a flujos con matriz propia)."""
    exigibles = documentos_exigibles(tramite)
    if exigibles is None:
        return []
    faltantes = []
    if "rut" in exigibles and not tramite.get("rut_resultado"):
        faltantes.append("RUT")
    # La exención declarada de Cámara de Comercio (entidades con régimen legal propio) sigue
    # siendo una vía válida también en gestión interna: fuerza revisión humana obligatoria.
    if "camara_comercio" in exigibles and not tramite.get("cc_resultado") and not tramite.get("cc_exencion"):
        faltantes.append("Cámara de Comercio")
    if "certificacion_bancaria" in exigibles and not tramite.get("cert_bancaria_resultado"):
        faltantes.append("Certificación bancaria")
    return faltantes


def cerrar_tramite(codigo, nombre_diligencia, cargo_diligencia, veracidad,
                   autorizacion_declarada=False, medio_autorizacion=None, medio_autorizacion_otro=None):
    tramite = TRAMITES.get(codigo)
    if not tramite:
        return {"error": "Trámite no encontrado."}
    if not (nombre_diligencia and cargo_diligencia and veracidad):
        return {"error": "Faltan datos de cierre: nombre, cargo y confirmación de veracidad."}

    problemas = _documentos_no_aptos_para_envio(tramite)
    if problemas:
        return {
            "error": (
                "No se puede enviar el formulario diligenciado: uno o más documentos no "
                "cumplen las características exigidas (vigencia u otro motivo de rechazo). "
                "Debe reemplazarlos antes de continuar."
            ),
            "detalle": problemas,
        }

    faltantes = _documentos_faltantes_para_cierre(tramite)
    if faltantes:
        return {
            "error": "No se puede cerrar el trámite: faltan documentos obligatorios para este flujo.",
            "detalle": faltantes,
        }

    if tramite.get("flujo") == FLUJO_GESTION_INTERNA:
        # Ley 1581 de 2012, art. 9: en este flujo el proveedor no pasa por el consentimiento del
        # portal, así que el solicitante interno debe declarar que la autorización del titular
        # existe y por qué medio se obtuvo. El sistema no puede verificarla -- queda registrada.
        if not autorizacion_declarada:
            return {"error": "Debe declarar que existe la autorización del titular para el tratamiento "
                             "de sus datos (Ley 1581 de 2012) antes de cerrar el trámite."}
        if medio_autorizacion not in CATALOGO_MEDIO_AUTORIZACION:
            return {"error": "Debe indicar el medio por el que se obtuvo la autorización del titular: "
                             + ", ".join(CATALOGO_MEDIO_AUTORIZACION.values()) + "."}
        if medio_autorizacion == "otro" and not (medio_autorizacion_otro or "").strip():
            return {"error": "Si el medio de autorización es \"otro\", debe especificarlo."}
        tramite["autorizacion_datos"] = {
            "declarada": True,
            "medio": medio_autorizacion,
            "medio_descripcion": CATALOGO_MEDIO_AUTORIZACION[medio_autorizacion],
            "medio_otro": (medio_autorizacion_otro or "").strip() or None,
            "declarado_por": nombre_diligencia,
            "timestamp": datetime.now(),
        }

    motivos = motivos_revision_obligatoria(tramite)
    tramite["revision_humana_obligatoria"] = bool(motivos)
    tramite["motivos_revision_obligatoria"] = motivos

    tramite["cierre"] = {
        "nombre_diligencia": nombre_diligencia,
        "cargo_diligencia": cargo_diligencia,
        "veracidad_confirmada": veracidad,
        "timestamp": datetime.now(),
    }
    tramite["estado"] = "enviado_v1"
    return construir_payload_tercero(tramite)
