# -*- coding: utf-8 -*-
# ARCHIVO GENERADO — no editar a mano.
# Fuente: Pipeline_IDP_Terceros.ipynb (celdas 6, 8, 10, 12, 14, 16, 18, 20, 22)
# Regenerar con: python scripts/build_src_from_notebook.py

from .parametros import PARAMETROS

import re
import json
from datetime import datetime


# =====================================================================
# CATÁLOGOS DE REFERENCIA (ficha 0.2: viven fuera de la lógica dura,
# como config editable, no como valores fijos dispersos en el código)
# =====================================================================

# Catálogo de Responsabilidades, Calidades y Atributos (casilla 53).
# Fuente: DIAN, "Instructivo de Calidad del Registro Único Tributario RUT"
# (IN-CAC-0237, versión 3) — catálogo oficial completo (48 códigos vigentes),
# no una lista reconstruida a partir de las muestras de prueba.
CATALOGO_RESPONSABILIDADES = {
    "01": "Aporte especial para la administración de justicia",
    "02": "Gravamen a los movimientos financieros",
    "03": "Impuesto al patrimonio",
    "04": "Impuesto sobre la renta y complementario régimen tributario especial",
    "05": "Impuesto sobre la renta y complementario régimen ordinario",
    "06": "Declaración de ingresos y patrimonio",
    "07": "Retención en la fuente a título de renta",
    "08": "Retención impuesto de timbre nacional",
    "09": "Retención en la fuente en el impuesto sobre las ventas",
    "10": "Obligado aduanero",
    "13": "Gran contribuyente",
    "14": "Informante de exógena",
    "15": "Autorretenedor",
    "16": "Obligación facturar por ingresos bienes y/o servicios excluidos",
    "17": "Profesionales de compra y venta de divisas",
    "18": "Precios de transferencia",
    "19": "Productor de bienes y/o servicios exentos (incluye exportadores)",
    "20": "Obtención NIT",
    "21": "Declarar ingreso o salida del país de divisas o moneda legal",
    "22": "Obligado a cumplir deberes formales a nombre de terceros",
    "23": "Agente de retención en ventas",
    "26": "Declaración individual precios de transferencia",
    "32": "Impuesto nacional a la gasolina y al ACPM",
    "33": "Impuesto nacional al consumo",
    "36": "Establecimiento permanente",
    "39": "Proveedor de servicios tecnológicos (PST)",
    "41": "Declaración anual de activos en el exterior",
    "42": "Obligado a llevar contabilidad",
    "45": "Autorretenedor de rendimientos financieros",
    "46": "IVA prestadores de servicios desde el exterior",
    "47": "Régimen Simple de Tributación - SIMPLE",
    "48": "Impuesto sobre las ventas - IVA",
    "49": "No responsable de IVA",
    "50": "No responsable de consumo restaurantes y bares",
    "52": "Facturador electrónico",
    "53": "Persona jurídica no responsable de IVA",
    "54": "Intercambio automático de información CRS",
    "55": "Informante de beneficiarios finales",
    "56": "Impuesto nacional al carbono",
    "58": "Intercambio automático de información FATCA",
    "59": "Autorretención especial renta",
    "60": "Autorretención por intereses y rendimientos financieros de entidades vigiladas por la Superintendencia Financiera",
    "61": "Autorretención por comisiones de entidades vigiladas por la Superintendencia Financiera",
    "62": "Impuesto nacional sobre productos plásticos de un solo uso (envases, embalajes, empaques)",
    "63": "Impuesto a las bebidas ultraprocesadas azucaradas",
    "64": "Impuesto a los productos comestibles ultraprocesados con alto contenido de azúcares, sodio o grasas saturadas",
    "65": "Renta - Presencia económica significativa en Colombia (PES)",
    "66": "Intercambio automático de información DPI",
}

VIGENCIA_MAXIMA_DIAS = {"RUT": PARAMETROS["vigencias_dias"]["rut"]}

# Códigos de casilla 53 que representan CAMBIO DE TRATAMIENTO TRIBUTARIO
# de alto impacto para el motor de deltas del ERP simulado (ver ficha Módulo 2,
# "Relevancia para el ERP y el motor de deltas").
CODIGOS_ALTO_IMPACTO_RESPONSABILIDADES = {"05", "47", "48", "52", "55"}

# Reglas tributarias derivadas de cada código de responsabilidad, para
# alimentar directamente las reglas del ERP simulado (Módulo 2, "Regla de
# negocio derivada"): cada código activa una bandera de negocio concreta.
REGLAS_TRIBUTARIAS_POR_RESPONSABILIDAD = {
    "05": "aplica_impuesto_renta_regimen_ordinario",
    "07": "aplica_retencion_en_la_fuente_renta",
    "14": "debe_reportar_informacion_exogena",
    "42": "obligado_a_llevar_contabilidad",
    "47": "pertenece_regimen_simple_tributacion",
    "48": "responsable_iva_debe_facturar_iva",
    "52": "obligado_facturacion_electronica",
    "55": "informante_beneficiarios_finales_rub",
}

# Catálogo de tipos de documento (casillas 25, 100, 111). Fuente: DIAN,
# "Instructivo de Calidad del Registro Único Tributario RUT" (IN-CAC-0237,
# versión 3) — catálogo oficial completo, no una lista reconstruida a partir
# de muestras. Necesario para la tupla (tipo_documento, numero_identificacion)
# que exige la búsqueda en motores de Compliance (SAGRILAFT/DIAN/Listas
# Restrictivas).
CATALOGO_TIPO_DOCUMENTO = {
    "11": "Registro Civil de Nacimiento",
    "12": "Tarjeta de Identidad",
    "13": "Cédula de Ciudadanía",
    "14": "Certificado Registraduría sin Identificación",
    "22": "Cédula de Extranjería",
    "31": "NIT",
    "33": "Identificación Extranjeros Diferente a NIT Asignado DIAN",
    "41": "Pasaporte",
    "42": "Documento de Identificación Extranjero",
    "43": "Sin Identificación del Exterior o para Uso Definido DIAN",
    "48": "Permiso por Protección Temporal (PPT)",
    "61": "Código de Patrimonio Autónomo",
}

# Códigos que el propio instructivo DIAN marca como YA NO HABILITADOS EN
# NINGUNA casilla (IN-CAC-0237, sección 8, párrafo previo a las
# subsecciones 8.1-8.12): si aparecen en un RUT es porque el tercero tiene
# un registro desactualizado, no es un error de nuestra extracción — la
# instrucción DIAN es re-registrar con un código vigente.
CODIGOS_TIPO_DOCUMENTO_OBSOLETOS = {
    "21": "Tarjeta de extranjería",
    "32": "Tipo de documento desconocido",
    "44": "Documento de identificación extranjeros persona Jurídica",
    "47": "Permiso especial de permanencia (PEP)",
}

# Códigos que el instructivo SÍ ofrece como opción seleccionable en la
# tabla de la casilla 100 (representante) y que la casilla 111 (socios)
# también admite ("en caso de haber elegido el NIT como tipo de
# identificación del socio..."), pero que el instructivo marca
# explícitamente "NO está habilitado" cuando aparecen en la casilla 25
# (tipo de documento de la persona natural identificándose a sí misma,
# secciones 8.6, 8.7, 8.10 y 8.12) — un representante o socio puede ser
# una figura sin cédula (persona jurídica, patrimonio autónomo, etc.),
# pero la persona natural titular del RUT no. Antes se validaban los 3
# casos contra un único catálogo compartido, lo cual era impreciso para
# estos 4 códigos.
CODIGOS_TIPO_DOCUMENTO_NO_VALIDOS_CASILLA_25 = {"31", "33", "43", "61"}

# Para la casilla 100 (Representación) el instructivo indica explícitamente:
# "los códigos 11 y 12 no se deben utilizar" (no aplica a quien ejerce
# representación legal, que debe ser mayor de edad).
CODIGOS_TIPO_DOCUMENTO_NO_VALIDOS_REPRESENTANTE = {"11", "12"}

# Catálogo de la casilla 89 (Estado actual) — 114 códigos, extraído del
# instructivo oficial completo IN-CAC-0237, sección 65 (páginas 187-225).
# Hallazgo relevante (Módulo 2, construcción): esta casilla NO es un simple
# activo/inactivo — es un historial de eventos regulatorios (liquidación,
# transformación societaria, cambio de régimen NIIF, ingreso a un grupo del
# Régimen Simple, zona franca, etc.), varios de los cuales pueden estar
# vigentes simultáneamente. Antes solo se reportaba el código crudo del
# último ítem como si fuera "el estado actual"; ahora se traduce cada uno.
CATALOGO_ESTADO_ACTUAL = {
    "01": "Inicio de promoción de acuerdo de reestructuración Ley 550/99",
    "02": "Acuerdo de reestructuración Ley 550/99",
    "03": "Cumplimiento del acuerdo de reestructuración Ley 550/99",
    "04": "En proceso concordatario",
    "05": "Acuerdo concordatario",
    "06": "Declaratoria de cumplimiento del acuerdo concordatario",
    "07": "Liquidación privada",
    "08": "Liquidación judicial",
    "09": "Liquidación obligatoria",
    "10": "Toma de posesión",
    "11": "Levantamiento de la medida de toma de posesión",
    "12": "Acuerdo de acreedores en toma de posesión",
    "13": "Liquidación forzosa administrativa",
    "14": "Acuerdo de acreedores en liquidación forzosa administrativa",
    "15": "Reapertura del proceso de liquidación forzosa administrativa",
    "16": "Liquidada",
    "17": "Supresión o liquidación de entidades u organismos administrativos",
    "18": "Sucesión ilíquida",
    "19": "Sucesión liquidada",
    "20": "Fusión (absorción- creación)",
    "21": "Transformación",
    "22": "Conversión",
    "23": "Escisión",
    "24": "Incorporación",
    "25": "Unificación",
    "26": "Incorporada",
    "27": "Fusión extinción de sociedad por absorción",
    "28": "Inversionista extranjero persona natural",
    "29": "Fusión/Creación de nueva sociedad",
    "30": "Fusión/extinción de sociedad por creación de nueva",
    "31": "Escisión parcial con nueva creación",
    "32": "Escisión total con nueva creación",
    "33": "Escisión total (extinción)",
    "34": "Reconstitución de sociedad disuelta / extinción",
    "35": "Reconstitución de sociedad disuelta /creación",
    "36": "Inicio de proceso de Reorganización Ley 1116 de 2006",
    "37": "Acuerdo de reorganización Ley 1116 de 2006",
    "38": "Terminación del Acuerdo de Reorganización por cumplimiento",
    "39": "Proceso de Liquidación Judicial Ley 1116 de 2006",
    "40": "Proceso de validación judicial de un acuerdo extrajudicial de reorganización Ley 1116 de 2006",
    "41": "Acuerdo Extrajudicial de Reorganización Ley 1116 de 2006",
    "42": "Acuerdo de reorganización dentro del proceso de liquidación judicial",
    "43": "Suspensión Proceso Liquidatorio",
    "44": "Continuación Proceso Liquidatorio",
    "45": "Beneficiario instrumentos de protección Ley 986 de 2005",
    "46": "Cese de instrumentos de protección Ley 986 de 2005",
    "47": "Mediana empresa acogida al beneficio Ley 590 de 2000",
    "48": "Pequeña empresa acogida al beneficio Ley 590 de 2000",
    "49": "Micro empresa acogida al beneficio Ley 590 de 2000",
    "50": "Terminación del proceso de reorganización por acuerdo de adjudicación Ley 1116 de 2006",
    "51": "Reapertura del proceso de liquidación judicial Ley 1116 de 2006",
    "52": "Inicio de proceso de insolvencia persona natural no comerciante",
    "53": "Terminación proceso insolvencia persona natural por incumplimiento",
    "54": "Suscriptor de Contrato de Estabilidad Jurídica Ley 963 de 2005",
    "56": "Agencia de Aduanas - OEA",
    "57": "Agente de Carga Internacional - OEA",
    "58": "Agente marítimo – OEA",
    "59": "Depósito Privado – OEA",
    "60": "Depósito Público – OEA",
    "61": "Exportador – OEA s eguridad y facilitación",
    "62": "Importador – OEA seguridad y facilitación",
    "63": "Intermediario Tráfico Postal y Envíos Urgentes y Depósitos – OEA",
    "64": "Puerto o Muelle de Servicio Público – OEA s eguridad y facilitación",
    "65": "Transportador Aéreo – OEA",
    "66": "Transportador Marítimo - OEA",
    "67": "Transportador Terrestre de Transito Aduanero Nacional - OEA",
    "68": "Transportador terrestre régimen de importación y/o exportación OEA",
    "69": "Usuario Operador de Zona Franca Permanente - OEA",
    "70": "Usuario Operador de Zona Franca Permanente Especial - OEA",
    "71": "Conformación Establecimiento Permanente",
    "72": "Cancelación Establecimiento Permanente",
    "73": "Número de identificación tributaria otorgado en el exterior",
    "74": "Información Proveedor de Servicios Tecnológicos PST",
    "75": "Registro sociedad con sede efectiva de administración en Colombia",
    "76": "Traslado fuera del país de sede efectiva administración de una s ociedad",
    "77": "Sustitución o cancelación definitiva inversión extranjera",
    "78": "Cancelación por orden de autoridad competente",
    "79": "Preparadores estados financieros NIIF G1 D 2420/15 - D 2784/12",
    "80": "Preparadores estados financieros NIIF G2 D 2420/15 - D 3022/13",
    "81": "Preparadores estados financieros NIIF G3 D 2420/15 – D 2706/12",
    "82": "Preparadores estados financieros Sector público G4",
    "83": "Preparadores estados financieros. Sector público G5 Res CGN 414/14",
    "84": "Preparadores estados financieros. Sector público G6 Res CGN 533/15",
    "87": "Persona natural fallecida reportada por Registraduría Nacional",
    "88": "Entidades que NO cumplen hipótesis Negocio en marcha",
    "89": "Usuario Aduanero con Trámite Simplificado",
    "90": "Exportador Autorizado",
    "91": "Nueva Sociedad que Inicia Actividades en ZOMAC",
    "92": "Grande empresa ZOMAC",
    "93": "Oficial de cumplimiento",
    "94": "Oficial de cumplimiento suplente",
    "100": "Simple Grupo 1",
    "101": "Simple Grupo 2",
    "104": "Postor para remate de bienes a cargo de la DIAN",
    "105": "Régimen de Compañías Holding Colombianas (CHC)",
    "106": "Régimen de Compañías Holding Colombianas (CHC)",
    "107": "Contribuyente que solicite voluntariamente retiro del régimen de Compañías Holding",
    "108": "Régimen de Compañías Holding Colombianas (CHC) Entidad Pública Descentralizada",
    "109": "Régimen especial ZESE",
    "110": "Administradores de Estructuras sin Personería Jurídica",
    "111": "Megainversionista",
    "112": "Megainversionista con contrato de estabilidad tributaria",
    "113": "Condición de Sociedad de Beneficio e Interés Colectivo (BIC)",
    "114": "Cancelación por cambio de género",
    "115": "Cancelación por duplicidad de NIT",
    "116": "Simple Grupo 3",
    "119": "Simple grupo 6",
    "120": "Cancelación prestador de servicio desde el exterior",
    "121": "PES en Colombia, con aplicación de la retefuente",
    "122": "PES en Colombia, sin aplicación de la retefuente",
    "123": "Cancelación de Presencia Económica Significativa en Colombia",
    "124": "Cancelación de persona natural extranjera sin domicilio fiscal, ni obligaciones en Colombia",
    "125": "Simple Grupo 3 Ley 2155/21 Servicios",
    "126": "Reorganización financiera Ley de quiebras de los EEUU",
}

# Subconjunto de códigos que representan inequívocamente que la empresa
# misma está en proceso de liquidación/disolución o intervenida — a
# diferencia de otros códigos "tipo Cancelación" del catálogo (ej. 114
# "Cancelación por cambio de género", 123 "Cancelación de PES") que son
# eventos administrativos puntuales sobre un atributo, no sobre la
# existencia de la empresa, y por eso NO se incluyen aquí a pesar de
# contener la palabra "cancelación" — evita falsos positivos de riesgo.
CODIGOS_ESTADO_RIESGO_DISOLUCION = {
    "07", "08", "09", "10", "13", "16", "19", "39", "51",
}

# Marcadores de país extranjero (best-effort, no exhaustivo): el alcance
# del proyecto es EXCLUSIVAMENTE proveedores nacionales (Colombia) — un
# documento que mencione explícitamente otro país no debe procesarse. No es
# un detector universal (no cubre todos los países del mundo), es un
# catálogo que se amplía según aparezcan más casos reales, igual que el
# catálogo de bancos de la sección 15.
PAISES_NO_SOPORTADOS_PATRONES = {
    "COREA DEL SUR": r"south\s+korea|rep[uú]blica\s+de\s+corea|republic\s+of\s+korea|\bseoul\b|\bkorean\s+taxation\b",
    "ESPAÑA": r"reino\s+de\s+espa[ñn]a|documento\s+nacional\s+de\s+identidad\b",
    "ESTADOS UNIDOS": r"united\s+states\s+of\s+america|\bU\.S\.\s+passport\b",
    "MÉXICO": r"estados\s+unidos\s+mexicanos|\bCURP\b",
    "PERÚ": r"rep[uú]blica\s+del\s+per[uú]|\bRUC\b.{0,20}per[uú]",
    "CHILE": r"rep[uú]blica\s+de\s+chile|\bRUT\s+chileno\b",
    "ARGENTINA": r"rep[uú]blica\s+argentina|\bCUIT\b",
    "ECUADOR": r"rep[uú]blica\s+del\s+ecuador",
    "PANAMÁ": r"rep[uú]blica\s+de\s+panam[aá]",
}


# Zonas que identifican al titular del documento. Un país extranjero mencionado en otra parte (por ejemplo la
# matriz de una sociedad colombiana, en su situación de control) no vuelve extranjero al titular: antes la detección
# se aplicaba al texto completo y rechazaba como PAIS_NO_SOPORTADO a una sociedad colombiana con matriz en Panamá.
_FIN_ZONA_TITULAR_CAMARA = re.compile(
    r"objeto\s+social|situaci[oó]n\s+de\s+control|grupo\s+empresarial|actividad\s+econ[oó]mica|"
    r"reformas\s+de\s+estatutos|representantes?\s+legales?|capital\s+autorizado",
    re.IGNORECASE,
)
_LINEA_DE_CONTROL = re.compile(r"matriz|controlante|subordinad|situaci[oó]n\s+de\s+control", re.IGNORECASE)
_LARGO_ZONA_CERTIFICACION = 1500


def _zona_titular(texto, zona):
    """Recorta el texto a la parte que identifica al titular según el tipo de documento."""
    if zona == "camara":
        # Encabezado, razón social, NIT y domicilio principal: todo lo anterior al objeto social y a la situación
        # de control, que es donde una sociedad colombiana nombra a su matriz extranjera.
        m = _FIN_ZONA_TITULAR_CAMARA.search(texto)
        return texto[:m.start()] if m else texto[:3000]
    if zona == "rut":
        # Hoja 1 sin las líneas de matriz o controlante (casilla 97) ni el valor que las sigue.
        lineas = texto.splitlines()
        conservadas, saltar = [], False
        for linea in lineas:
            if saltar:
                saltar = False
                continue
            if _LINEA_DE_CONTROL.search(linea):
                saltar = True
                continue
            conservadas.append(linea)
        return "\n".join(conservadas)
    if zona == "certificacion":
        # Membrete y arranque de la carta del banco.
        return texto[:_LARGO_ZONA_CERTIFICACION]
    raise ValueError(f"zona desconocida: {zona!r} (use 'camara', 'rut' o 'certificacion')")


def detectar_pais_extranjero(texto, zona=None):
    """
    Devuelve el nombre del país detectado si el documento menciona
    explícitamente un país distinto a Colombia (catálogo best-effort), o
    None si no se encontró ningún marcador — la ausencia de marcador NO
    implica que el documento sea colombiano, solo que no se encontró
    evidencia explícita de lo contrario (se prefiere no rechazar por
    falsos positivos sobre rechazar de más).

    Con `zona` ('camara', 'rut' o 'certificacion') solo se mira la parte del
    documento que identifica al titular (ver _zona_titular); sin ella se
    revisa el texto completo, como antes.
    """
    if zona is not None:
        texto = _zona_titular(texto, zona)
    for pais, patron in PAISES_NO_SOPORTADOS_PATRONES.items():
        if re.search(patron, texto, re.IGNORECASE):
            return pais
    return None


# =====================================================================
# UTILIDADES GENERALES
# =====================================================================

def _solo_digitos(s):
    return re.sub(r"\D", "", s or "")


def _es_linea_de_etiqueta(linea):
    """
    Heurística para decidir si una línea es una ETIQUETA del formulario
    (y por tanto el campo correspondiente vino vacío) en vez de un VALOR.
    Las etiquetas del RUT siempre empiezan con 'NN.' o son encabezados de
    sección en mayúsculas conocidos.
    """
    linea = linea.strip()
    if not linea:
        return True
    if re.match(r"^\d{1,3}\.\s", linea):
        return True
    if linea in {"IDENTIFICACIÓN", "UBICACIÓN", "CLASIFICACIÓN",
                 "Usuarios aduaneros Exportadores", "Representación",
                 "Socios y/o Miembros de Juntas Directivas, Consorcios, Uniones Temporales"}:
        return True
    return False


def extraer_fecha_generacion(texto_pagina):
    m = re.search(r"Fecha generación documento PDF:\s*(\d{2}-\d{2}-\d{4})", texto_pagina)
    return m.group(1) if m else None


def validar_vigencia_rut(fecha_generacion_str, fecha_referencia=None):
    """Regla BLOQUEANTE de la ficha (2.1.1 y 2.3), política de la organización: RUT vencido si supera 90 días."""
    if not fecha_generacion_str:
        return {"vigente": None, "dias_transcurridos": None,
                "motivo": "No se encontró la fecha de generación del documento"}
    fecha_gen = datetime.strptime(fecha_generacion_str, "%d-%m-%Y")
    fecha_ref = fecha_referencia if fecha_referencia is not None else datetime.now()
    if not hasattr(fecha_ref, "hour"):  # una fecha sin hora (date) se toma a medianoche
        fecha_ref = datetime(fecha_ref.year, fecha_ref.month, fecha_ref.day)
    dias = (fecha_ref - fecha_gen).days
    if dias < 0:
        # Fecha de generación posterior a hoy: no es un caso de vigencia normal,
        # es casi siempre un dígito de año mal leído (OCR) o mal digitado —
        # se marca como anomalía para revisión manual, no como "vigente".
        return {
            "vigente": None,
            "dias_transcurridos": dias,
            "limite_dias": VIGENCIA_MAXIMA_DIAS["RUT"],
            "motivo": (
                "La fecha de generación del documento es posterior a la fecha "
                "actual — probable error de lectura (OCR o digitación), no una "
                "fecha real. Revisar manualmente antes de calcular vigencia."
            ),
        }
    return {
        "vigente": dias <= VIGENCIA_MAXIMA_DIAS["RUT"],
        "dias_transcurridos": dias,
        "limite_dias": VIGENCIA_MAXIMA_DIAS["RUT"],
    }


def detectar_tipo_contribuyente(texto_hoja1):
    """Casilla 24. No asume un valor por defecto si no reconoce ninguno."""
    if re.search(r"Persona natural o suce\s*sión ilíquida", texto_hoja1, re.IGNORECASE):
        return "natural"
    if re.search(r"Persona jurídica", texto_hoja1, re.IGNORECASE):
        return "juridica"
    return None


def validar_tipo_documento(codigo, contexto=None):
    """
    Valida el código de tipo de documento contra el catálogo oficial DIAN
    (casillas 25/100/111, IN-CAC-0237). Necesario porque la búsqueda en
    Compliance (SAGRILAFT/DIAN/Listas Restrictivas) exige la tupla exacta
    (tipo_documento, numero_identificacion) — un código no reconocido o
    ya no habilitado debe marcarse, no pasar silenciosamente.

    `contexto`:
      - "representante" activa la regla adicional del instructivo ("los
        códigos 11 y 12 no se deben utilizar" en la casilla 100).
      - "casilla_25" activa la regla de que 31/33/43/61 NO están
        habilitados ahí específicamente (sí lo están para casillas 100 y
        111) — ver CODIGOS_TIPO_DOCUMENTO_NO_VALIDOS_CASILLA_25.
    """
    if contexto == "representante" and codigo in CODIGOS_TIPO_DOCUMENTO_NO_VALIDOS_REPRESENTANTE:
        return {
            "valido": False,
            "descripcion": CATALOGO_TIPO_DOCUMENTO.get(codigo),
            "advertencia": (
                f"Código de tipo de documento '{codigo}' ({CATALOGO_TIPO_DOCUMENTO.get(codigo)}) "
                "no debe utilizarse para quien ejerce representación legal, según el "
                "instructivo DIAN IN-CAC-0237 (casilla 100) — revisar manualmente."
            ),
        }
    if contexto == "casilla_25" and codigo in CODIGOS_TIPO_DOCUMENTO_NO_VALIDOS_CASILLA_25:
        return {
            "valido": False,
            "descripcion": CATALOGO_TIPO_DOCUMENTO.get(codigo),
            "advertencia": (
                f"Código de tipo de documento '{codigo}' ({CATALOGO_TIPO_DOCUMENTO.get(codigo)}) "
                "no está habilitado para la casilla 25 según el instructivo DIAN IN-CAC-0237 "
                "(sí es válido para representantes/socios, casillas 100/111) — revisar "
                "manualmente, puede indicar un registro desactualizado."
            ),
        }
    if codigo in CODIGOS_TIPO_DOCUMENTO_OBSOLETOS:
        return {
            "valido": False,
            "descripcion": CODIGOS_TIPO_DOCUMENTO_OBSOLETOS[codigo],
            "advertencia": (
                f"Código de tipo de documento '{codigo}' ({CODIGOS_TIPO_DOCUMENTO_OBSOLETOS[codigo]}) "
                "ya no está habilitado por la DIAN (IN-CAC-0237) — el tercero tiene un "
                "registro desactualizado; corresponde actualización de datos, no un "
                "error de extracción."
            ),
        }
    if codigo in CATALOGO_TIPO_DOCUMENTO:
        return {"valido": True, "descripcion": CATALOGO_TIPO_DOCUMENTO[codigo]}
    return {
        "valido": False,
        "descripcion": None,
        "advertencia": (
            f"Código de tipo de documento '{codigo}' no está en el catálogo "
            "vigente DIAN (IN-CAC-0237) — la tupla (tipo_documento, numero_"
            "identificacion) para Compliance no puede darse por confiable "
            "hasta revisión manual."
        ),
    }


# =====================================================================
# HOJA 1 — Identificación, Ubicación, Clasificación
# =====================================================================

def parsear_hoja1(texto, fecha_referencia=None):
    lineas = [l.rstrip() for l in texto.split("\n") if l.strip()]
    r = {"campos": {}, "advertencias": []}

    def campo(nombre, valor, categoria, confianza, casilla=""):
        r["campos"][nombre] = {
            "valor": valor, "categoria": categoria,
            "confianza": confianza, "casilla": casilla, "hoja": 1,
        }

    def buscar(patron, flags=0):
        for l in lineas:
            m = re.search(patron, l, flags)
            if m:
                return m, l
        return None, None

    # --- Concepto (2) ---
    m, _ = buscar(r"2\.\s*Concepto\s+(\d)\s*(\d)\s+(.+)$")
    if m:
        campo("concepto_codigo", m.group(1) + m.group(2), "A", 0.95, "2")
        campo("concepto_texto", m.group(3).strip(), "A", 0.95, "2")

    # --- Número de formulario (4) ---
    m, _ = buscar(r"4\.\s*Número de formulario\s+(\d+)")
    if m:
        campo("numero_formulario", m.group(1), "A", 0.98, "4")

    # --- NIT + DV (5-6) + Dirección seccional (12) ---
    m, _ = buscar(r"^([\d\s]{5,20})\s+(.+?)\s+(\d\s*\d)$")
    # línea típica: "9 0 0 1 0 0 2 0 1 8 Impuestos y Aduanas de Montería 1 2"
    encontrado = False
    for l in lineas:
        mm = re.match(r"^((?:\d\s*){6,15})([A-Za-zÁÉÍÓÚÑáéíóúñ].+?)\s+(\d\s*\d)$", l)
        if mm:
            digitos = _solo_digitos(mm.group(1))
            campo("nit", digitos[:-1], "A", 0.98, "5")
            campo("dv", digitos[-1], "A", 0.98, "6")
            campo("direccion_seccional", mm.group(2).strip(), "B", 0.85, "12")
            encontrado = True
            break
    if not encontrado:
        r["advertencias"].append("No se pudo extraer NIT/DV/Dirección seccional (línea casillas 5-6-12)")

    # --- Tipo de contribuyente (24) [+ tipo/número documento si es natural] ---
    tipo_persona = detectar_tipo_contribuyente(texto)
    campo("tipo_persona", tipo_persona, "A", 0.95 if tipo_persona else 0.0, "24")

    if tipo_persona == "juridica":
        m, _ = buscar(r"^Persona jurídica\s+(\d)$")
        if m:
            campo("tipo_contribuyente_codigo", m.group(1), "A", 0.95, "24")
        # Razón social (35): línea siguiente a la etiqueta "35. Razón social"
        for i, l in enumerate(lineas):
            if re.match(r"^35\.\s*Razón social", l):
                if i + 1 < len(lineas) and not _es_linea_de_etiqueta(lineas[i + 1]):
                    campo("razon_social", lineas[i + 1].strip(), "A", 0.95, "35")
                else:
                    r["advertencias"].append("Razón social no encontrada tras la etiqueta 35")
                break

    elif tipo_persona == "natural":
        m, _ = buscar(
            r"^Persona natural o suce\s*sión ilíquida\s+(\d)\s+(.+?)\s+(\d\s*\d)\s+((?:\d\s*)+)$"
        )
        if m:
            campo("tipo_contribuyente_codigo", m.group(1), "A", 0.95, "24")
            campo("tipo_documento_texto", m.group(2).strip(), "A", 0.9, "25")
            codigo_doc = _solo_digitos(m.group(3))
            campo("tipo_documento_codigo", codigo_doc, "A", 0.9, "25")
            val = validar_tipo_documento(codigo_doc, contexto="casilla_25")
            campo("tipo_documento_catalogo", val["descripcion"], "A", 0.95 if val["valido"] else 0.0, "25")
            if not val["valido"]:
                r["advertencias"].append(val["advertencia"])
            campo("numero_identificacion", _solo_digitos(m.group(4)), "A", 0.95, "26")
        else:
            r["advertencias"].append("No se pudo parsear la línea de tipo de contribuyente (natural)")
        # Nombre completo: línea siguiente a "31. Primer apellido..."
        for i, l in enumerate(lineas):
            if re.match(r"^31\.\s*Primer apellido", l):
                if i + 1 < len(lineas) and not _es_linea_de_etiqueta(lineas[i + 1]):
                    campo("nombre_completo", lineas[i + 1].strip(), "A", 0.9, "31-34")
                else:
                    r["advertencias"].append("Nombre completo no encontrado tras la etiqueta 31-34")
                break
    else:
        r["advertencias"].append("Tipo de contribuyente (casilla 24) no reconocido: revisión manual obligatoria")

    # --- Ubicación (38-40) ---
    m, _ = buscar(
        r"^38\.\s*País\s+39\.\s*Departamento\s+40\.\s*Ciudad/Municipio$"
    )
    for i, l in enumerate(lineas):
        if re.match(r"^38\.\s*País", l):
            if i + 1 < len(lineas):
                mm = re.match(
                    r"^(\S+)\s+((?:\d\s*){3})(.+?)\s+((?:\d\s*){2})(.+?)\s+((?:\d\s*){3})$",
                    lineas[i + 1]
                )
                if mm:
                    campo("pais", mm.group(1), "A", 0.9, "38")
                    campo("departamento", mm.group(3).strip(), "B", 0.85, "39")
                    campo("ciudad", mm.group(5).strip(), "B", 0.85, "40")
                else:
                    r["advertencias"].append(f"Línea de ubicación no reconocida: '{lineas[i+1]}'")
            break

    # --- Dirección principal (41) ---
    for i, l in enumerate(lineas):
        if re.match(r"^41\.\s*Dirección principal", l):
            if i + 1 < len(lineas) and not _es_linea_de_etiqueta(lineas[i + 1]):
                campo("direccion_principal", lineas[i + 1].strip(), "B", 0.85, "41")
            break

    # --- Correo electrónico (42) ---
    m, _ = buscar(r"42\.\s*Correo electrónico\s+(\S+@\S+)")
    if m:
        campo("correo_electronico", m.group(1), "B", 0.9, "42")

    # --- Teléfonos (44-45) ---
    m, _ = buscar(r"44\.\s*Teléfono\s*1\s+((?:\d\s*)+?)\s*45\.\s*Teléfono\s*2\s*((?:\d\s*)*)$")
    if m:
        tel1 = _solo_digitos(m.group(1))
        tel2 = _solo_digitos(m.group(2))
        campo("telefono_1", tel1 or None, "B", 0.85, "44")
        campo("telefono_2", tel2 or None, "B", 0.85, "45")

    # --- Actividad económica (46-47 únicamente) ---
    # Ajuste de alcance solicitado: se excluye actividad secundaria (48-49) y
    # otras actividades/ocupación/establecimientos (50-52). El ERP solo recibe
    # la fuente primaria generadora de ingresos del tercero (casilla 46-47).
    # Esto también resuelve de raíz la ambigüedad de separación que existía
    # en el bloque completo de dígitos concatenados.
    for i, l in enumerate(lineas):
        if re.match(r"^46\.\s*Código", l):
            if i + 1 < len(lineas):
                digitos = _solo_digitos(lineas[i + 1])
                if len(digitos) >= 12:
                    campo("actividad_principal_codigo", digitos[0:4], "B", 0.9, "46")
                    campo("actividad_principal_fecha", digitos[4:12], "B", 0.9, "47")
                else:
                    r["advertencias"].append(f"Línea de actividad económica más corta de lo esperado: '{lineas[i+1]}'")
            break

    # --- Responsabilidades, Calidades y Atributos (53) ---
    # Fuente confiable: las líneas de DESCRIPCIÓN llevan el código como prefijo
    # ("07- Retención..."), incluso cuando hay varias por línea (documentos con
    # muchos códigos, ver RUT de la Empresa E). Se usa esto en vez del bloque de dígitos
    # crudos, que pierde los ceros a la izquierda y no es splitteable sin ambigüedad.
    idx_53 = None
    idx_fin = None
    for i, l in enumerate(lineas):
        if re.match(r"^53\.\s*Código", l):
            idx_53 = i
        if idx_53 is not None and i > idx_53 and re.match(r"^Usuarios aduaneros", l):
            idx_fin = i
            break
    responsabilidades = []
    if idx_53 is not None:
        bloque = " ".join(lineas[idx_53 + 1: idx_fin if idx_fin else idx_53 + 15])
        for cm in re.finditer(r"(\d{2})\s*-\s*(.+?)(?=\d{2}\s*-|$)", bloque):
            codigo, desc = cm.group(1), cm.group(2).strip()
            responsabilidades.append({
                "codigo": codigo,
                "descripcion_en_documento": desc,
                "descripcion_catalogo": CATALOGO_RESPONSABILIDADES.get(codigo, "(no está en catálogo local, verificar)"),
                "alto_impacto_tributario": codigo in CODIGOS_ALTO_IMPACTO_RESPONSABILIDADES,
                "regla_tributaria_erp": REGLAS_TRIBUTARIAS_POR_RESPONSABILIDAD.get(codigo),
            })
    r["responsabilidades"] = responsabilidades
    campo("responsabilidades_count", len(responsabilidades), "B", 0.85 if responsabilidades else 0.0, "53")

    # Banderas tributarias agregadas a nivel de tercero — listas para que el
    # ERP simulado las consuma directamente sin tener que re-recorrer la
    # lista de responsabilidades (Módulo 2, "Regla de negocio derivada").
    codigos_presentes = {resp["codigo"] for resp in responsabilidades}
    banderas_tributarias = {
        bandera: (codigo in codigos_presentes)
        for codigo, bandera in REGLAS_TRIBUTARIAS_POR_RESPONSABILIDAD.items()
    }
    r["banderas_tributarias"] = banderas_tributarias

    # --- Fecha de generación del documento + validación de vigencia (bloqueante) ---
    fecha_gen = extraer_fecha_generacion(texto)
    campo("fecha_generacion_documento", fecha_gen, "A", 0.98 if fecha_gen else 0.0, "-")
    r["vigencia"] = validar_vigencia_rut(fecha_gen, fecha_referencia)

    r["tipo_persona"] = tipo_persona
    return r


# =====================================================================
# HOJA 2 (solo jurídica) — Vigencia de la empresa y Composición del capital
# =====================================================================

def parsear_hoja2(texto):
    r = {"campos": {}, "advertencias": []}

    def campo(nombre, valor, categoria, confianza, casilla=""):
        r["campos"][nombre] = {
            "valor": valor, "categoria": categoria,
            "confianza": confianza, "casilla": casilla, "hoja": 2,
        }

    # Vigencia de la empresa (80-81) — puede traer 1 fecha (solo constitución)
    # o 2 fechas (constitución + última reforma) según si hubo reforma.
    m = re.search(r"80\.\s*Desde\s+((?:\d\s*)+)$", texto, re.MULTILINE)
    if m:
        digitos = _solo_digitos(m.group(1))
        fechas = [digitos[i:i + 8] for i in range(0, len(digitos), 8)]
        campo("vigencia_desde_constitucion", fechas[0] if len(fechas) >= 1 else None, "A", 0.85, "80")
        campo("vigencia_desde_reforma", fechas[1] if len(fechas) >= 2 else None, "A", 0.8, "80")
    else:
        r["advertencias"].append("No se encontró la casilla 80 (Vigencia - Desde)")

    m = re.search(r"81\.\s*Hasta\s+((?:\d\s*)+?)\s+87\.", texto)
    if m:
        digitos = _solo_digitos(m.group(1))
        fechas = [digitos[i:i + 8] for i in range(0, len(digitos), 8)]
        campo("vigencia_hasta_constitucion", fechas[0] if len(fechas) >= 1 else None, "A", 0.85, "81")
        campo("vigencia_hasta_reforma", fechas[1] if len(fechas) >= 2 else None, "A", 0.8, "81")
    else:
        r["advertencias"].append("No se encontró la casilla 81 (Vigencia - Hasta)")

    # Composición del capital (82-87)
    patrones_capital = {
        "capital_nacional_pct": r"82\.\s*Nacional\s+([\d\s]+?)\s*%",
        "capital_nacional_publico_pct": r"83\.\s*Nacional público\s+([\d\s\.]+?)\s*%",
        "capital_nacional_privado_pct": r"84\.\s*Nacional privado\s+([\d\s\.]+?)\s*%",
        "capital_extranjero_pct": r"85\.\s*Extranjero\s+([\d\s]+?)\s*%",
        "capital_extranjero_publico_pct": r"86\.\s*Extranjero público\s+([\d\s\.]+?)\s*%",
        "capital_extranjero_privado_pct": r"87\.\s*Extranjero privado\s+([\d\s\.]+?)\s*%",
    }
    for nombre, patron in patrones_capital.items():
        m = re.search(patron, texto)
        if m:
            valor = re.sub(r"\s+", "", m.group(1))
            campo(nombre, valor, "B", 0.85, "82-87")
        else:
            r["advertencias"].append(f"No se encontró el campo de composición de capital: {nombre}")

    # Estado actual (89-90) — puede tener varias filas. Cada código se
    # traduce contra el catálogo oficial (114 códigos, IN-CAC-0237, sección
    # 65): NO es un simple activo/inactivo, es un historial de eventos
    # regulatorios que pueden coexistir (ver CATALOGO_ESTADO_ACTUAL). Se
    # marca explícitamente cuando algún ítem corresponde a liquidación/
    # disolución/toma de posesión de la empresa misma (subconjunto
    # CODIGOS_ESTADO_RIESGO_DISOLUCION, no todo el catálogo).
    estados = []
    for m in re.finditer(r"^(\d)\s*((?:\d\s*)+?)-\s*$", texto, re.MULTILINE):
        item = m.group(1)
        resto = _solo_digitos(m.group(2))
        if len(resto) > 8:
            estado_codigo, fecha = resto[:-8], resto[-8:]
            descripcion = (
                CATALOGO_ESTADO_ACTUAL.get(estado_codigo)
                or CATALOGO_ESTADO_ACTUAL.get(estado_codigo.zfill(2))
                or CATALOGO_ESTADO_ACTUAL.get(str(int(estado_codigo)))
                or "(código no está en el catálogo IN-CAC-0237 — verificar manualmente)"
            )
            estados.append({
                "item": item, "estado_codigo": estado_codigo,
                "descripcion": descripcion, "fecha_cambio_estado": fecha,
                "riesgo_alto_disolucion": estado_codigo in CODIGOS_ESTADO_RIESGO_DISOLUCION,
            })
    r["estado_actual"] = estados
    if estados:
        ultimo = estados[-1]
        campo("estado_actual_vigente", ultimo["estado_codigo"], "A", 0.8, "89")
        campo("estado_actual_vigente_descripcion", ultimo["descripcion"], "A", 0.8, "89")
        if any(e["riesgo_alto_disolucion"] for e in estados):
            r["advertencias"].append(
                "La casilla 89 (Estado actual) registra un evento de liquidación/disolución/"
                "toma de posesión de la empresa — revisar antes de vincular como tercero activo."
            )
    else:
        r["advertencias"].append("No se pudo extraer 'Estado actual' (casilla 89) — revisar manualmente")

    # Vinculación económica — casilla 97 (Nombre o razón social de la matriz
    # o controlante). Hallazgo del instructivo IN-CAC-0237 (Módulo 2,
    # construcción): el RUT trae su propia versión de "situación de
    # control", independiente de la que ya se extrae de Cámara de
    # Comercio (sección 14) — confirmado contra un documento real (Empresa E),
    # donde ambas fuentes coinciden en la misma matriz extranjera (Empresa E,
    # Panamá), un cruce valioso para compliance/beneficiario
    # final. Las casillas 93 (código de vinculación), 94 (nombre del
    # grupo) y 95-96 (NIT/DV de la matriz, solo aplica si es colombiana)
    # quedan sin extraer: en el único documento real con dato poblado se
    # imprimen con las etiquetas entrelazadas por columnas angostas — solo
    # la 97 se pudo aislar con confianza.
    lineas_h2 = [l.rstrip() for l in texto.split(chr(10)) if l.strip()]
    for i, l in enumerate(lineas_h2):
        if re.match(r"^97\.\s*Nombre o razón social de la matriz", l):
            if i + 1 < len(lineas_h2) and not _es_linea_de_etiqueta(lineas_h2[i + 1]):
                campo("nombre_matriz_o_controlante", lineas_h2[i + 1].strip(), "B", 0.8, "97")
            break

    return r


# =====================================================================
# HOJA 3 (solo jurídica) — Representación
# =====================================================================

def parsear_hoja3(texto):
    lineas = [l.rstrip() for l in texto.split("\n") if l.strip()]
    representantes = []
    advertencias = []

    i = 0
    while i < len(lineas):
        if re.match(r"^98\.\s*Representación", lineas[i]):
            rep = {}
            # línea de datos de representación (tipo + código + fecha), si existe
            if i + 1 < len(lineas) and not _es_linea_de_etiqueta(lineas[i + 1]):
                m = re.match(r"^(.+?)\s+(\d\s*\d)\s+((?:\d\s*)+)$", lineas[i + 1])
                if m:
                    rep["tipo_representacion_texto"] = m.group(1).strip()
                    rep["tipo_representacion_codigo"] = _solo_digitos(m.group(2))
                    rep["fecha_inicio_representacion"] = _solo_digitos(m.group(3))
                i += 2
            else:
                i += 1  # slot vacío, sin datos de representación
                # aun así puede no haber más nada para este slot; seguimos al siguiente '98.'
                # (no agregamos representante si no hay ningún dato más adelante)

            # etiqueta "100. Tipo de documento..." + su línea de datos
            if i < len(lineas) and re.match(r"^100\.\s*Tipo de documento", lineas[i]):
                i += 1
                if i < len(lineas) and not _es_linea_de_etiqueta(lineas[i]):
                    m = re.match(r"^(.+?)\s+(\d\s*\d)\s+((?:\d\s*)+)$", lineas[i])
                    if m:
                        rep["tipo_documento_texto"] = m.group(1).strip()
                        codigo_doc = _solo_digitos(m.group(2))
                        rep["tipo_documento_codigo"] = codigo_doc
                        rep["numero_identificacion"] = _solo_digitos(m.group(3))
                        val = validar_tipo_documento(codigo_doc, contexto="representante")
                        rep["tipo_documento_catalogo"] = val["descripcion"]
                        if not val["valido"]:
                            advertencias.append(val["advertencia"])
                    i += 1
                    # posible línea suelta con el índice del ítem (ej. "1")
                    if i < len(lineas) and re.match(r"^\d$", lineas[i].strip()):
                        i += 1

            # etiqueta "104. Primer apellido..." + su línea de datos (nombre completo)
            if i < len(lineas) and re.match(r"^104\.\s*Primer apellido", lineas[i]):
                i += 1
                if i < len(lineas) and not _es_linea_de_etiqueta(lineas[i]):
                    rep["nombre_completo"] = lineas[i].strip()
                    i += 1

            # etiqueta de cierre del bloque
            if i < len(lineas) and re.match(r"^108\.\s*Número de Identificación Tributaria", lineas[i]):
                i += 1

            if rep:
                rep["categoria"] = "B"
                rep["confianza"] = 0.85
                rep["hoja"] = 3
                representantes.append(rep)
        else:
            i += 1

    return {"representantes": representantes, "advertencias": advertencias}


# =====================================================================
# HOJA 4 (solo jurídica) — Socios y/o Miembros de Junta Directiva
# =====================================================================

def parsear_hoja4(texto):
    lineas = [l.rstrip() for l in texto.split("\n") if l.strip()]
    socios = []
    advertencias = []

    i = 0
    while i < len(lineas):
        if re.match(r"^111\.\s*Tipo de documento", lineas[i]):
            socio = {}
            i += 1
            if i < len(lineas) and not _es_linea_de_etiqueta(lineas[i]):
                # Ej: "NIT 3 1 8 3 0 0 5 8 6 8 1 7 ESTADOS UNIDOS 2 4 9"
                # o:  "Documento de Identi4 2 4 9 4 8 2 0 0 4 8 3 1 5 1 6 6 PANAMA 5 8 0"
                l = lineas[i]
                m = re.match(r"^([A-Za-zÁÉÍÓÚÑáéíóúñ .]+?)(\d\s*\d)\s+((?:\d\s*)+?)\s+([A-ZÁÉÍÓÚÑ ]+?)\s+((?:\d\s*){3})$", l)
                if m:
                    socio["tipo_documento_texto"] = m.group(1).strip()
                    codigo_doc = _solo_digitos(m.group(2))
                    socio["tipo_documento_codigo"] = codigo_doc
                    socio["identificacion_raw"] = _solo_digitos(m.group(3))
                    socio["nacionalidad"] = m.group(4).strip()
                    val = validar_tipo_documento(codigo_doc)
                    socio["tipo_documento_catalogo"] = val["descripcion"]
                    if not val["valido"]:
                        advertencias.append(val["advertencia"])
                    socio["_nota"] = ("identificacion_raw incluye número + DV concatenados sin "
                                       "separar de forma no ambigua; revisar manualmente (categoría B)")
                else:
                    advertencias.append(f"Línea de tipo de documento/nacionalidad de socio no reconocida: '{l}'")
                    socio["linea_cruda"] = l
                i += 1
                # posible línea suelta con índice del ítem
                if i < len(lineas) and re.match(r"^\d$", lineas[i].strip()):
                    i += 1

            # nombre / razón social
            if i < len(lineas) and re.match(r"^119\.\s*Razón social", lineas[i]):
                i += 1
                if i < len(lineas) and not _es_linea_de_etiqueta(lineas[i]):
                    socio["razon_social_o_nombre"] = lineas[i].strip()
                    i += 1

            # valor capital, % participación, fechas
            if i < len(lineas) and re.match(r"^120\.\s*Valor capital", lineas[i]):
                i += 1
                if i < len(lineas) and not _es_linea_de_etiqueta(lineas[i]):
                    m = re.match(
                        r"^([\d,\.]+)\s+((?:\d\s*)+?\.\s*(?:\d\s*)+)\s*((?:\d\s*)+)?$",
                        lineas[i]
                    )
                    if m:
                        socio["valor_capital"] = m.group(1)
                        socio["porcentaje_participacion"] = re.sub(r"\s+", "", m.group(2))
                        socio["fecha_ingreso"] = _solo_digitos(m.group(3)) if m.group(3) else None
                    else:
                        socio["valor_capital_participacion_raw"] = lineas[i]
                    i += 1

            if socio:
                socio["categoria"] = "B"
                socio["confianza"] = 0.8
                socio["hoja"] = 4
                socios.append(socio)
        else:
            i += 1

    return {"socios": socios, "advertencias": advertencias}


# =====================================================================
# ESCENARIO "PDF ESCANEADO" — OCR (Hoja 1 únicamente)
# =====================================================================
# Calibrado contra 3 RUT escaneados reales (CamScanner). A diferencia del
# parser de PDF nativo, aquí NO se puede confiar en anclas de texto exactas
# porque el OCR introduce ruido variable línea a línea. La estrategia es:
#   1) Una compuerta de calidad a nivel de documento: si la confianza media
#      de OCR es muy baja, no se inventan campos — se marca todo el
#      documento para digitación manual (ficha 2.2: "Documento borroso /
#      mala calidad → extraer lo posible; marcar de baja confianza").
#   2) Para el NIT (el campo más crítico y el que peor lee el OCR estándar,
#      porque los dígitos vienen en recuadros individuales que se confunden
#      con los bordes de la tabla): recorte dirigido a la región de la
#      casilla 5-6 + varias configuraciones de OCR, y VALIDACIÓN CRUZADA
#      contra el dígito de verificación oficial DIAN. Un candidato solo se
#      acepta si su DV calculado coincide con el DV leído.
#   3) Para el resto de campos (tipo de persona, nombre/razón social, fecha
#      de generación): expresiones tolerantes al ruido sobre el texto OCR
#      completo, con confianza siempre menor que su equivalente nativo.

OCR_CONFIANZA_MINIMA_DOCUMENTO = PARAMETROS["ocr"]["confianza_minima_rut"]  # umbral calibrado: separa limpiamente
                                      # los 2 documentos utilizables (67, 73)
                                      # del ilegible (52.5) en las pruebas reales

# Pesos del algoritmo oficial de dígito de verificación del NIT colombiano
# (Resolución DIAN vigente). Validado contra 3 pares NIT/DV reales conocidos
# antes de usarse aquí.
_PESOS_DV_NIT = [3, 7, 13, 17, 19, 23, 29, 37, 41, 43, 47, 53, 59, 67, 71]


def calcular_dv_nit(nit):
    """Dígito de verificación oficial DIAN para un NIT (sin el propio DV)."""
    nit = nit.zfill(15)[-15:]
    total = sum(int(d) * p for d, p in zip(reversed(nit), _PESOS_DV_NIT))
    resto = total % 11
    return resto if resto in (0, 1) else 11 - resto


def _confianza_media_ocr(imagen):
    import pytesseract
    data = pytesseract.image_to_data(imagen, lang="spa", config="--psm 6",
                                      output_type=pytesseract.Output.DICT)
    confs = [int(c) for c in data["conf"] if int(c) >= 0]
    return (sum(confs) / len(confs)) if confs else 0.0


def _localizar_caja_nit(imagen):
    """
    Recuadro de recorte para la casilla NIT (5-6), como fracción del tamaño
    de página en vez de píxeles fijos o detección dinámica por OCR de la
    etiqueta. Se probó detectar la etiqueta "(NIT)" con OCR y usar su
    posición para calcular el recorte, pero esa posición trae su propio
    ruido de OCR: un corrimiento de apenas 15 px cambió por completo el
    resultado en las pruebas. Al ser el mismo template DIAN, un recuadro
    fijo (calibrado sobre las 3 muestras reales, expresado como fracción de
    la página para tolerar distintos DPI de escaneo) es más estable.
    """
    ancho, alto = imagen.size
    izq, arr, der, aba = 0.0121, 0.2123, 0.3629, 0.2394
    return (int(izq * ancho), int(arr * alto), int(der * ancho), int(aba * alto))


def extraer_nit_ocr(imagen):
    """
    Devuelve (nit, dv, checksum_valido, detalle). Prueba varias
    configuraciones de OCR y varios corrimientos verticales pequeños sobre
    el recorte de la casilla NIT (la segmentación de texto de Tesseract es
    sensible a corrimientos de pocos píxeles en este tipo de recuadros con
    dígitos individuales) y se queda con la primera combinación cuyo DV
    calculado coincida con el DV leído. Si ninguna coincide, devuelve el
    candidato más frecuente marcado como no validado — es preferible
    marcarlo así que aceptar un NIT sin verificar.
    """
    import pytesseract
    izq, arr, der, aba = _localizar_caja_nit(imagen)
    alto_caja = aba - arr

    candidatos = []
    for corrimiento in (0, -15, 15, -30, 30):
        recorte = imagen.crop((izq, arr + corrimiento, der, aba + corrimiento))
        for psm in (6, 7, 11):
            txt = pytesseract.image_to_string(
                recorte, config=f"--psm {psm} -c tessedit_char_whitelist=0123456789"
            )
            digitos = "".join(ch for ch in txt if ch.isdigit())
            if 10 <= len(digitos) <= 12:
                candidatos.append((psm, corrimiento, digitos))

    for psm, corrimiento, digitos in candidatos:
        nit, dv = digitos[:-1], digitos[-1]
        if str(calcular_dv_nit(nit)) == dv:
            return nit, dv, True, f"validado con psm {psm}, corrimiento {corrimiento}px"

    if candidatos:
        # Sin validación posible: se reporta el candidato más repetido entre
        # todos los intentos (más robusto que tomar el primero al azar).
        from collections import Counter
        conteo = Counter(d for _, _, d in candidatos)
        digitos = conteo.most_common(1)[0][0]
        nit, dv = digitos[:-1], digitos[-1]
        return nit, dv, False, "ningún candidato pasó la validación del DV — revisar manualmente"

    return None, None, False, "no se pudo leer ningún dígito en la región del NIT"


def detectar_tipo_persona_ocr(texto):
    if re.search(r"Persona\s+natural", texto, re.IGNORECASE):
        return "natural"
    if re.search(r"Persona\s+jur[ií1]dica", texto, re.IGNORECASE):
        return "juridica"
    return None


_EXCLUIR_CANDIDATO_NOMBRE = {
    "IDENTIFICACION", "IDENTIFICACIÓN", "UBICACION", "UBICACIÓN", "CLASIFICACION",
    "CLASIFICACIÓN", "COLOMBIA", "DIAN", "IMPORTANTE", "BOGOTA", "BOGOTÁ",
    "RAZON", "RAZÓN", "SOCIAL", "NOMBRE", "COMERCIAL",
}
_PATRON_TOKEN_NOMBRE = re.compile(r"[A-ZÁÉÍÓÚÑ]{2,}(?:[\s\.]+[A-ZÁÉÍÓÚÑ\.]{1,}){1,5}")


def _mejores_candidatos_nombre(ventana):
    candidatos = []
    for m in _PATRON_TOKEN_NOMBRE.finditer(ventana):
        cand = m.group(0).strip()
        palabras = [p for p in re.split(r"[\s\.]+", cand) if p]
        if len(palabras) >= 2 and all(p.upper() not in _EXCLUIR_CANDIDATO_NOMBRE for p in palabras):
            candidatos.append(cand)
    candidatos.sort(key=len, reverse=True)
    return candidatos


def extraer_nombre_o_razon_social_ocr(texto, tipo_persona):
    """
    Best-effort: busca el candidato de texto en mayúsculas más largo dentro
    de la ventana donde debería estar el nombre/razón social. No garantiza
    capturar el nombre completo (el ruido de OCR puede cortar una palabra a
    mitad, como se vio en las pruebas) — por eso siempre se marca con
    confianza reducida y para revisión, independientemente del resultado.
    """
    if tipo_persona == "juridica":
        i1 = texto.find("Razón social")
        if i1 == -1:
            i1 = texto.find("azón social")
        ventana = texto[i1:i1 + 150] if i1 >= 0 else ""
    else:
        i1 = texto.find("Identificaci")
        i2 = texto.find("Razón social")
        if i2 == -1:
            i2 = i1 + 400 if i1 >= 0 else 400
        ventana = texto[i1:i2] if i1 >= 0 and i2 > i1 else ""
    candidatos = _mejores_candidatos_nombre(ventana)
    return candidatos[0] if candidatos else None


_PATRON_FECHA_GENERACION_OCR = re.compile(
    r"[Ff]echa\s+\S*aci\S*n?\s+documento\s+\S{2,4}[:\-]?\s*"
    r"([\d]{2,4}[\-/][\d]{2}[\-/][\d]{2,4}\s*/?\s*[\d]{1,2}[:\-\.][\d]{2}[:\-\.]?[\d]{0,2}\s*[APap]\.?[Mm]\.?)"
)


def extraer_fecha_generacion_ocr(texto):
    m = _PATRON_FECHA_GENERACION_OCR.search(texto)
    return m.group(1) if m else None


# Política de vigencia por flujo (ficha 1.8). El flujo de vinculación RECHAZA un documento
# vencido (comportamiento original); el de gestión interna lo deja avanzar pero lo marca
# para revisión humana obligatoria. Quién usa cada política vive en POLITICA_VIGENCIA_POR_FLUJO
# (Módulo 1) -- aquí solo se define qué hace cada una sobre el resultado de un extractor.
POLITICA_VIGENCIA_RECHAZAR = "RECHAZAR"
POLITICA_VIGENCIA_REVISION_OBLIGATORIA = "REVISION_OBLIGATORIA"


def aplicar_politica_vigencia(resultado, motivo_bloqueo, mensaje_rechazo, advertencia_revision,
                              politica=POLITICA_VIGENCIA_RECHAZAR):
    """
    Aplica la política de vigencia a un resultado de extracción ya marcado como vencido.
    Devuelve True si el documento queda bloqueado (RECHAZAR) y False si el trámite puede
    seguir (REVISION_OBLIGATORIA: los datos se conservan, el resultado queda marcado con
    revision_humana_obligatoria y la tipificación DOC_VENCIDO para la métrica de mejora
    continua, y nunca podrá ir a aprobación automática).
    """
    if politica == POLITICA_VIGENCIA_REVISION_OBLIGATORIA:
        resultado["revision_humana_obligatoria"] = True
        tipificaciones = resultado.setdefault("tipificaciones_sugeridas", [])
        if "DOC_VENCIDO" not in tipificaciones:
            tipificaciones.append("DOC_VENCIDO")
        resultado.setdefault("advertencias", []).append(advertencia_revision)
        return False
    resultado["estado"] = "RECHAZADO"
    resultado["motivo_bloqueo"] = motivo_bloqueo
    resultado["mensaje_usuario"] = mensaje_rechazo
    return True


def extraer_rut_ocr(pdf_path, dpi=300, politica_vigencia=POLITICA_VIGENCIA_RECHAZAR, fecha_referencia=None):
    import pytesseract
    from pdf2image import convert_from_path

    paginas_img = convert_from_path(pdf_path, dpi=dpi)
    if not paginas_img:
        return {"archivo": pdf_path, "estado": "ERROR", "mensaje_usuario": "No se pudo rasterizar el PDF."}

    imagen = paginas_img[0]
    confianza_doc = _confianza_media_ocr(imagen)

    if confianza_doc < OCR_CONFIANZA_MINIMA_DOCUMENTO:
        # No se inventan campos sobre una imagen ilegible: se documenta el
        # motivo y se deja el texto crudo disponible para digitación manual,
        # en vez de fallar silenciosamente o forzar una extracción no confiable.
        texto_crudo = pytesseract.image_to_string(imagen, lang="spa", config="--psm 6")
        return {
            "archivo": pdf_path,
            "estado": "OCR_BAJA_CONFIANZA",
            "confianza_ocr_documento": round(confianza_doc, 1),
            "umbral_minimo": OCR_CONFIANZA_MINIMA_DOCUMENTO,
            "mensaje_usuario": (
                "El documento escaneado tiene calidad de imagen insuficiente "
                "para extracción automática confiable. Requiere digitación manual."
            ),
            "texto_ocr_crudo": texto_crudo,
        }

    texto = pytesseract.image_to_string(imagen, lang="spa", config="--psm 6")

    pais_extranjero = detectar_pais_extranjero(texto, zona="rut")
    if pais_extranjero:
        return {
            "archivo": pdf_path,
            "estado": "PAIS_NO_SOPORTADO",
            "pais_detectado": pais_extranjero,
            "confianza_ocr_documento": round(confianza_doc, 1),
            "mensaje_usuario": (
                f"Este documento menciona a {pais_extranjero}, no a Colombia. El proyecto "
                "solo procesa proveedores nacionales (Colombia) — no se puede procesar."
            ),
        }
    if "identificaci" not in texto.lower() or "tributari" not in texto.lower():
        return {
            "archivo": pdf_path,
            "estado": "DOCUMENTO_NO_VALIDO",
            "confianza_ocr_documento": round(confianza_doc, 1),
            "mensaje_usuario": (
                "El documento no parece ser un RUT colombiano (no se reconoció el texto del "
                "formulario). Verifique que cargó el archivo correcto."
            ),
            "texto_ocr_crudo": texto,
        }

    resultado = {
        "archivo": pdf_path,
        "estado": "OK_OCR",
        "fuente": "ocr",
        "confianza_ocr_documento": round(confianza_doc, 1),
        "campos": {},
        "advertencias": [
            "Extracción vía OCR (PDF escaneado): todos los campos tienen "
            "confianza reducida frente a su equivalente en PDF nativo y "
            "deben confirmarse manualmente antes de actualizar el ERP."
        ],
    }

    def campo(nombre, valor, categoria, confianza, casilla=""):
        resultado["campos"][nombre] = {
            "valor": valor, "categoria": categoria, "confianza": confianza,
            "casilla": casilla, "hoja": 1, "fuente": "ocr",
        }

    nit, dv, checksum_valido, detalle_nit = extraer_nit_ocr(imagen)
    campo("nit", nit, "A", 0.9 if checksum_valido else 0.15, "5")
    campo("dv", dv, "A", 0.9 if checksum_valido else 0.15, "6")
    resultado["nit_checksum_valido"] = checksum_valido
    resultado["nit_checksum_detalle"] = detalle_nit
    if not checksum_valido:
        resultado["advertencias"].append(
            f"El NIT leído por OCR no pasó la validación del dígito de "
            f"verificación oficial DIAN ({detalle_nit}) — NO usar sin "
            f"confirmación manual contra el documento."
        )

    tipo_persona = detectar_tipo_persona_ocr(texto)
    campo("tipo_persona", tipo_persona, "A", 0.7 if tipo_persona else 0.0, "24")
    resultado["tipo_persona"] = tipo_persona

    nombre = extraer_nombre_o_razon_social_ocr(texto, tipo_persona)
    campo(
        "razon_social" if tipo_persona == "juridica" else "nombre_completo",
        nombre, "A" if tipo_persona == "juridica" else "A", 0.5 if nombre else 0.0,
        "35" if tipo_persona == "juridica" else "31-34",
    )
    if nombre:
        resultado["advertencias"].append(
            f"'{nombre}' es un best-effort de OCR y puede estar incompleto "
            "(el ruido de OCR puede cortar palabras) — confirmar contra el documento."
        )

    fecha_gen = extraer_fecha_generacion_ocr(texto)
    campo("fecha_generacion_documento", fecha_gen, "A", 0.75 if fecha_gen else 0.0, "-")
    # validar_vigencia_rut espera solo "dd-mm-yyyy"; el valor OCR trae fecha+hora.
    fecha_gen_solo_fecha = fecha_gen.split()[0] if fecha_gen else None
    resultado["vigencia"] = validar_vigencia_rut(fecha_gen_solo_fecha, fecha_referencia)

    # Misma regla BLOQUEANTE que el camino nativo (ver extraer_rut) -- hueco real
    # encontrado al construir la matriz de cobertura: este camino calculaba la
    # vigencia pero nunca la usaba para rechazar, así que un RUT escaneado vencido
    # quedaba como "OK_OCR" en vez de "RECHAZADO" (confirmado con un documento real,
    # 106 días vencido) [VERIFICAR D6: la sección 9 cuenta 96 días para el mismo RUT]. La interfaz del portal igual lo bloqueaba por una revisión
    # de vigencia aparte, pero cerrar_tramite -- la defensa en profundidad agregada
    # para el camino nativo -- solo miraba el estado, así que este caso se le
    # escapaba por completo y el trámite se podía cerrar igual.
    if resultado["vigencia"].get("vigente") is False:
        aplicar_politica_vigencia(
            resultado, "documento_vencido",
            (
                f"El RUT tiene {resultado['vigencia']['dias_transcurridos']} días desde su generación "
                f"(máximo permitido: {resultado['vigencia']['limite_dias']} días) — documento vencido, "
                "debe reemplazarse por uno actualizado antes de continuar."
            ),
            (
                f"El RUT tiene {resultado['vigencia']['dias_transcurridos']} días desde su generación "
                f"(máximo permitido: {resultado['vigencia']['limite_dias']} días) — documento vencido: "
                "el trámite continúa, pero queda en revisión humana obligatoria."
            ),
            politica_vigencia,
        )

    return resultado


# =====================================================================
# ORQUESTADOR
# =====================================================================

def extraer_rut(pdf_path, politica_vigencia=POLITICA_VIGENCIA_RECHAZAR, fecha_referencia=None):
    import pdfplumber
    from pdfplumber.utils.exceptions import PdfminerException

    try:
        with pdfplumber.open(pdf_path) as pdf:
            paginas = [(p.extract_text() or "") for p in pdf.pages]
    except PdfminerException as e:
        causa_original = e.args[0] if e.args else None
        if type(causa_original).__name__ == "PDFPasswordIncorrect":
            # Validación BLOQUEANTE (ajuste solicitado): no se enruta a OCR ni
            # a revisión con error técnico. Se detiene el trámite de inmediato
            # y se devuelve la instrucción exacta que debe ver el asociado.
            return {
                "archivo": pdf_path,
                "estado": "BLOQUEADO",
                "motivo_bloqueo": "archivo_protegido_con_contrasena",
                "mensaje_usuario": (
                    "El archivo PDF está protegido con contraseña y no puede "
                    "procesarse. Debe cargar nuevamente el documento sin "
                    "protección para continuar con el trámite."
                ),
            }
        # Otro tipo de falla de lectura (archivo corrupto, no es un PDF válido, etc.)
        # — esto sí es un error técnico genuino, se reporta como tal.
        return {
            "archivo": pdf_path,
            "estado": "ERROR",
            "motivo_bloqueo": "archivo_no_procesable",
            "mensaje_usuario": "El archivo no pudo abrirse como PDF válido. Verifique el archivo y cárguelo nuevamente.",
            "detalle_tecnico": str(causa_original),
        }

    if not paginas or len(paginas[0].strip()) < 200:
        # Escenario "PDF escaneado" (ficha 2.2): enrutar a OCR en vez de
        # limitarse a señalarlo como fuera de alcance.
        return extraer_rut_ocr(pdf_path, politica_vigencia=politica_vigencia, fecha_referencia=fecha_referencia)

    texto_pagina1 = paginas[0]
    pais_extranjero = detectar_pais_extranjero(texto_pagina1, zona="rut")
    if pais_extranjero:
        return {
            "archivo": pdf_path,
            "estado": "PAIS_NO_SOPORTADO",
            "pais_detectado": pais_extranjero,
            "mensaje_usuario": (
                f"Este documento menciona a {pais_extranjero}, no a Colombia. El proyecto "
                "solo procesa proveedores nacionales (Colombia) — no se puede procesar."
            ),
        }
    if "identificaci" not in texto_pagina1.lower() or "tributari" not in texto_pagina1.lower():
        return {
            "archivo": pdf_path,
            "estado": "DOCUMENTO_NO_VALIDO",
            "mensaje_usuario": (
                "El documento no parece ser un RUT colombiano (no se encontró el texto del "
                "formulario del Registro Único Tributario). Verifique que cargó el archivo "
                "correcto."
            ),
        }


    resultado = {"archivo": pdf_path, "estado": "OK", "num_hojas": len(paginas)}
    hoja1 = parsear_hoja1(paginas[0], fecha_referencia)
    resultado.update(hoja1)

    pais_domicilio = (hoja1.get("campos", {}).get("pais") or {}).get("valor")
    if pais_domicilio and pais_domicilio.strip().upper() != "COLOMBIA":
        resultado["estado"] = "PAIS_NO_SOPORTADO"
        resultado["pais_detectado"] = pais_domicilio
        resultado["mensaje_usuario"] = (
            f"El RUT declara domicilio en \"{pais_domicilio}\", no en Colombia. El proyecto "
            "solo procesa proveedores nacionales — no se puede procesar."
        )
        return resultado

    if not (hoja1.get("campos", {}).get("nit") or {}).get("valor") and not hoja1.get("tipo_persona"):
        resultado["estado"] = "DOCUMENTO_NO_VALIDO"
        resultado["mensaje_usuario"] = (
            "No se pudo reconocer NIT ni tipo de contribuyente en este documento — no parece "
            "ser un RUT colombiano válido. Verifique que cargó el archivo correcto."
        )
        return resultado

    # Regla BLOQUEANTE (ficha 2.1.1 y 2.3), política de la organización: RUT vencido si supera 90 días. Ya se calculaba
    # en r["vigencia"], pero el orquestador nunca lo usaba para rechazar el documento —
    # a diferencia de Cámara de Comercio y certificación bancaria, que sí bloquean aquí
    # mismo. Corregido tras detectar la inconsistencia: un documento vencido no debe dejar
    # ni siquiera continuar el trámite, no basta con reportar la fecha.
    vigencia_rut = resultado.get("vigencia") or {}
    if vigencia_rut.get("vigente") is False:
        bloquea = aplicar_politica_vigencia(
            resultado, "documento_vencido",
            (
                f"El RUT tiene {vigencia_rut['dias_transcurridos']} días desde su generación "
                f"(máximo permitido: {vigencia_rut['limite_dias']} días) — documento vencido, "
                "debe reemplazarse por uno actualizado antes de continuar."
            ),
            (
                f"El RUT tiene {vigencia_rut['dias_transcurridos']} días desde su generación "
                f"(máximo permitido: {vigencia_rut['limite_dias']} días) — documento vencido: "
                "el trámite continúa, pero queda en revisión humana obligatoria."
            ),
            politica_vigencia,
        )
        # Con REVISION_OBLIGATORIA no se corta aquí: las hojas 2-4 (representantes y socios)
        # se siguen extrayendo -- son justo los datos que hoy se omiten por urgencia (ficha 1.8).
        if bloquea:
            return resultado

    if hoja1.get("tipo_persona") == "juridica":
        for i, texto_pagina in enumerate(paginas[1:], start=2):
            if "Hoja 2" in texto_pagina or re.search(r"\bHoja 2\b", texto_pagina):
                r2 = parsear_hoja2(texto_pagina)
                resultado["campos"].update(r2["campos"])
                resultado["advertencias"].extend(r2["advertencias"])
                resultado.setdefault("estado_actual", r2.get("estado_actual", []))
            elif "Hoja 3" in texto_pagina or "Representación" in texto_pagina:
                r3 = parsear_hoja3(texto_pagina)
                resultado["representantes"] = r3["representantes"]
                resultado["advertencias"].extend(r3["advertencias"])
            elif "Hoja 4" in texto_pagina or "Socios y/o Miembros" in texto_pagina:
                r4 = parsear_hoja4(texto_pagina)
                resultado["socios"] = r4["socios"]
                resultado["advertencias"].extend(r4["advertencias"])
            # Hoja 5 (Revisor fiscal / Contador) queda fuera de alcance (categoría C-opcional)

    return resultado
