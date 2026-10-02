# -*- coding: utf-8 -*-
# ARCHIVO GENERADO — no editar a mano.
# Fuente: Modulo2_Extraccion_RUT.ipynb (celdas 58, 60, 62)
# Regenerar con: python scripts/build_src_from_notebook.py

import re
import gradio as gr
from datetime import datetime, timedelta
from .rut import extraer_rut
from .camara_comercio import extraer_camara_comercio, cruzar_rut_camara_comercio
from .certificacion_bancaria import extraer_certificacion_bancaria
from .modulo6 import guardar_documento, RUTA_BASE_REPOSITORIO

# =====================================================================
# "ERP simulado" mínimo — solo para demostrar la regla de duplicidad del
# Backoffice (ficha 1.0). El Módulo 5 real (ERP simulado completo) no está
# construido todavía; esto es un placeholder in-memory para este prototipo.
# =====================================================================
MAESTRO_TERCEROS_DEMO = {
    "000000000": {"razon_social": "EMPRESA SINTETICA ALFA S.A.S.", "tipo_persona": "juridica"},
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
VIGENCIA_ENLACE_DIAS = 15
_contador_tramites = [0]


def _nuevo_codigo_tramite():
    _contador_tramites[0] += 1
    return f"TRM-{_contador_tramites[0]:06d}"


# =====================================================================
# BACKOFFICE — 1.0 registro inicial + 1.0.1 correo de invitación (simulado)
# =====================================================================

def generar_invitacion(nit, tipo_persona, razon_social_ref, tipo_relacion, correo_destino):
    nit = (nit or "").strip()
    if not nit or not tipo_persona or not correo_destino:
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
        "correo_destino": correo_destino,
        "tipo_tramite": tipo_tramite,
        "fecha_creacion": ahora,
        "fecha_expiracion": ahora + timedelta(days=VIGENCIA_ENLACE_DIAS),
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
    if datetime.now() > tramite["fecha_expiracion"]:
        return (codigo, f"❌ El enlace del trámite `{codigo}` **expiró** el "
                f"{tramite['fecha_expiracion'].strftime('%d-%m-%Y')}. Debe reenviarse desde el Backoffice.",
                gr.update(visible=False))
    info = (
        f"✅ Trámite `{codigo}` abierto — tipo: **{tramite['tipo_tramite']}**, "
        f"persona esperada: **{tramite['tipo_persona_esperado']}**, "
        f"vence el {tramite['fecha_expiracion'].strftime('%d-%m-%Y')}."
    )
    return codigo, info, gr.update(visible=True)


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
    resultado = extraer_rut(ruta_archivo)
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
    if vigencia.get("vigente") is False:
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

    ruta_archivo = archivo.name if hasattr(archivo, "name") else archivo
    resultado = extraer_camara_comercio(ruta_archivo)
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
    tramite["medio_pago"] = medio
    if medio == "transferencia":
        return ("➡️ Debe cargar la certificación bancaria (obligatoria para transferencia).",
                gr.update(visible=True), gr.update(visible=False))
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

    ruta = archivo.name if hasattr(archivo, "name") else archivo
    resultado = extraer_certificacion_bancaria(ruta)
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
    #   - OMITIRLO: solo el NIT ("000000000") — Bancolombia.
    #   - INCLUIRLO concatenado sin separador ("0000000000" = NIT 000000000
    #     + DV 7) — Itaú. Comparar solo contra el NIT sin DV habría
    #     rechazado por error este caso real y válido.
    #   - SEPARARLO con un delimitador ("000000000-7", "000.000.000-7") —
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
    return {"erp": payload_erp, "compliance": payload_compliance}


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
    for etiqueta, resultado in (
        ("RUT", tramite.get("rut_resultado")),
        ("Cámara de Comercio", tramite.get("cc_resultado")),
        ("certificación bancaria", tramite.get("cert_bancaria_resultado")),
    ):
        if not resultado:
            continue
        if resultado.get("estado") == "RECHAZADO":
            problemas.append(f"{etiqueta}: {resultado.get('mensaje_usuario', 'documento rechazado')}")
        elif (resultado.get("vigencia") or {}).get("vigente") is False:
            problemas.append(f"{etiqueta}: documento vencido (vigencia calculada como no vigente).")
    return problemas


def cerrar_tramite(codigo, nombre_diligencia, cargo_diligencia, veracidad):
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

    tramite["cierre"] = {
        "nombre_diligencia": nombre_diligencia,
        "cargo_diligencia": cargo_diligencia,
        "veracidad_confirmada": veracidad,
        "timestamp": datetime.now(),
    }
    tramite["estado"] = "enviado_v1"
    return construir_payload_tercero(tramite)
