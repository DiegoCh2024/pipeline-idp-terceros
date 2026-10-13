# -*- coding: utf-8 -*-
# ARCHIVO GENERADO — no editar a mano.
# Fuente: Modulo2_Extraccion_RUT.ipynb (celdas 31, 33, 35, 37, 39)
# Regenerar con: python scripts/build_src_from_notebook.py

from .parametros import PARAMETROS
import re
from datetime import datetime, timedelta
from .rut import (
    detectar_pais_extranjero, aplicar_politica_vigencia, POLITICA_VIGENCIA_RECHAZAR,
)

VIGENCIA_MAXIMA_DIAS_CC = PARAMETROS["vigencias_dias"]["camara_comercio"]

_MESES = {
    "enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5, "junio": 6,
    "julio": 7, "agosto": 8, "septiembre": 9, "octubre": 10, "noviembre": 11,
    "diciembre": 12,
}


def _solo_digitos(s):
    return re.sub(r"\D", "", s or "")


def _parsear_fecha_texto(s):
    """'23 de enero de 2015' -> date. Formato usado en todo el certificado
    salvo la fecha de expedición, que trae su propio formato por cámara."""
    m = re.search(r"(\d{1,2})\s+de\s+(\w+)\s+de\s+(\d{4})", s, re.IGNORECASE)
    if not m:
        return None
    dia, mes_txt, anio = m.group(1), m.group(2).lower(), m.group(3)
    mes = _MESES.get(mes_txt)
    if not mes:
        return None
    return datetime(int(anio), mes, int(dia))


def _parsear_fecha_expedicion(texto):
    """
    La fecha de expedición viene en DOS formatos distintos según la Cámara
    de Comercio que emite el certificado (se vio en los 2 documentos reales
    de prueba, de dos cámaras distintas):
      - Montería: "Fecha expedición: 25/08/2026 - 10:21:07"  (numérico)
      - Bogotá:   "Fecha Expedición: 2 de septiembre de 2026 Hora: 16:12:25" (texto)
    Ambos deben soportarse — no se puede asumir un único formato de cámara.
    """
    m = re.search(r"Fecha\s+[Ee]xpedici[oó]n:\s*(\d{2})/(\d{2})/(\d{4})", texto)
    if m:
        return datetime(int(m.group(3)), int(m.group(2)), int(m.group(1)))
    m = re.search(r"Fecha\s+[Ee]xpedici[oó]n:\s*(\d{1,2}\s+de\s+\w+\s+de\s+\d{4})", texto)
    if m:
        return _parsear_fecha_texto(m.group(1))
    return None


def validar_vigencia_cc(fecha_expedicion, fecha_referencia=None):
    """Regla BLOQUEANTE (ficha 1.1): Cámara de Comercio vigente si expedición <= 30 días."""
    if not fecha_expedicion:
        return {"vigente": None, "dias_transcurridos": None,
                "motivo": "No se encontró la fecha de expedición del certificado"}
    fecha_ref = fecha_referencia if fecha_referencia is not None else datetime.now()
    if not hasattr(fecha_ref, "hour"):  # una fecha sin hora (date) se toma a medianoche
        fecha_ref = datetime(fecha_ref.year, fecha_ref.month, fecha_ref.day)
    dias = (fecha_ref - fecha_expedicion).days
    if dias < 0:
        return {
            "vigente": None, "dias_transcurridos": dias,
            "limite_dias": VIGENCIA_MAXIMA_DIAS_CC,
            "motivo": ("La fecha de expedición del certificado es posterior a la fecha actual "
                       "— probable error de lectura, no una fecha real. Revisar manualmente."),
        }
    return {
        "vigente": dias <= VIGENCIA_MAXIMA_DIAS_CC,
        "dias_transcurridos": dias,
        "limite_dias": VIGENCIA_MAXIMA_DIAS_CC,
    }


def validar_ultimo_ano_renovado(anio_renovado, fecha_referencia=None):
    """
    Regla BLOQUEANTE (ficha 2.1.2, regla 2): la renovación de la Cámara de
    Comercio es anual y su plazo máximo legal es el último día calendario
    de marzo. Eso significa que, ANTES del 31 de marzo del año en curso,
    una empresa con "último año renovado" = año anterior todavía está al
    día — su plazo de renovación de este año simplemente no ha vencido
    todavía. Comparar solo contra el año en curso sin este matiz rechazaría
    de forma incorrecta a cualquier empresa que consulte entre enero y
    marzo, antes de haber renovado ese año.
    """
    if not anio_renovado:
        return {"al_dia": None, "motivo": "No se encontró el último año renovado"}
    anio_renovado = int(anio_renovado)
    fecha_ref = fecha_referencia if fecha_referencia is not None else datetime.now()
    if not hasattr(fecha_ref, "hour"):  # una fecha sin hora (date) se toma a medianoche
        fecha_ref = datetime(fecha_ref.year, fecha_ref.month, fecha_ref.day)
    plazo_maximo_renovacion = datetime(fecha_ref.year, 3, 31)
    dentro_de_plazo_de_renovacion = fecha_ref <= plazo_maximo_renovacion
    anios_validos = {fecha_ref.year, fecha_ref.year - 1} if dentro_de_plazo_de_renovacion \
        else {fecha_ref.year}
    al_dia = anio_renovado in anios_validos
    if al_dia:
        motivo = None
    elif dentro_de_plazo_de_renovacion:
        motivo = (
            f"El último año renovado ({anio_renovado}) no está al día para el "
            f"{fecha_ref.strftime('%d-%m-%Y')} — se acepta {fecha_ref.year} o {fecha_ref.year - 1} "
            f"(todavía dentro del plazo legal de renovación hasta el 31 de marzo de {fecha_ref.year})."
        )
    else:
        motivo = (
            f"El último año renovado ({anio_renovado}) no corresponde al año en curso "
            f"({fecha_ref.year}) — ya pasó el plazo legal de renovación (31 de marzo)."
        )
    return {
        "al_dia": al_dia,
        "anio_renovado": anio_renovado,
        "anio_actual": fecha_ref.year,
        "dentro_de_plazo_legal_de_renovacion": dentro_de_plazo_de_renovacion,
        "motivo": motivo,
    }

def parsear_camara_comercio(texto_completo, fecha_referencia=None):
    """
    Parser calibrado contra 2 Certificados de Existencia y Representación
    Legal reales (Cámara de Comercio de Montería y de Bogotá), ambos de
    sociedades S.A.S. Ver limitaciones al final del módulo: el listado de
    socios/accionistas con % de participación NO está disponible en este
    documento para SAS (el libro de accionistas es privado en Colombia) —
    solo se reporta el capital agregado.
    """
    r = {"campos": {}, "advertencias": [], "representantes": [], "revisores_fiscales": []}

    def campo(nombre, valor, categoria, confianza, seccion=""):
        r["campos"][nombre] = {"valor": valor, "categoria": categoria,
                                "confianza": confianza, "seccion": seccion}

    # --- Cámara de Comercio emisora (encabezado) ---
    m = re.search(r"C[aá]mara de Comercio de ([A-Za-zÁÉÍÓÚÑáéíóúñ ]+)", texto_completo)
    if m:
        campo("camara_comercio_emisora", m.group(1).strip(), "A", 0.95, "encabezado")

    # --- Fecha de expedición + vigencia (BLOQUEANTE) ---
    fecha_exp = _parsear_fecha_expedicion(texto_completo)
    campo("fecha_expedicion", fecha_exp.strftime("%d-%m-%Y") if fecha_exp else None,
          "A", 0.95 if fecha_exp else 0.0, "encabezado")
    r["vigencia"] = validar_vigencia_cc(fecha_exp, fecha_referencia)
    if not fecha_exp:
        r["advertencias"].append("No se pudo extraer la fecha de expedición del certificado")

    # --- Código de verificación ---
    m = re.search(r"C[OÓ]DIGO DE VERIFICACI[OÓ]N\s+(\S+)", texto_completo)
    if m:
        campo("codigo_verificacion", m.group(1), "B", 0.9, "encabezado")

    # --- Razón social ---
    m = re.search(r"Raz[oó]n [Ss]ocial\s*:\s*(.+)", texto_completo)
    if m:
        campo("razon_social", m.group(1).strip(), "A", 0.95, "identificacion")
    else:
        r["advertencias"].append("No se pudo extraer la razón social")

    # --- NIT + DV: dos formatos vistos ("900150015-8" y "800150003 7") ---
    m = re.search(r"\bNit\s*:\s*(\d[\d\s]*\d)[-\s](\d)\b", texto_completo)
    if m:
        campo("nit", _solo_digitos(m.group(1)), "A", 0.95, "identificacion")
        campo("dv", m.group(2), "A", 0.95, "identificacion")
    else:
        r["advertencias"].append("No se pudo extraer NIT/DV")

    # --- Domicilio ---
    m = re.search(r"Domicilio(?:\s+principal)?\s*:\s*(.+)", texto_completo)
    if m:
        campo("domicilio", m.group(1).strip(), "B", 0.85, "identificacion")

    # --- Matrícula ---
    m = re.search(r"Matr[ií]cula No\.?\s*:?\s*(\d+)", texto_completo)
    if m:
        campo("matricula_no", m.group(1), "A", 0.95, "matricula")

    m = re.search(r"Fecha de matr[ií]cula(?:\s+en esta C[aá]mara de Comercio)?\s*:\s*(.+)", texto_completo)
    if m:
        fecha = _parsear_fecha_texto(m.group(1))
        campo("fecha_matricula", fecha.strftime("%d-%m-%Y") if fecha else m.group(1).strip(),
              "A", 0.95 if fecha else 0.6, "matricula")

    # --- Último año renovado (BLOQUEANTE: debe ser el año en curso) ---
    m = re.search(r"[UÚ]ltimo a[ñn]o renovado\s*:\s*(\d{4})", texto_completo)
    if m:
        campo("ultimo_ano_renovado", m.group(1), "A", 0.95, "matricula")
        r["ultimo_ano_renovado_vigente"] = validar_ultimo_ano_renovado(m.group(1), fecha_referencia)
    else:
        r["advertencias"].append("No se pudo extraer el último año renovado")

    m = re.search(r"Fecha de renovaci[oó]n\s*:\s*(.+)", texto_completo)
    if m:
        fecha = _parsear_fecha_texto(m.group(1))
        campo("fecha_renovacion", fecha.strftime("%d-%m-%Y") if fecha else m.group(1).strip(),
              "A", 0.95 if fecha else 0.6, "matricula")

    # --- Término de duración (vigencia societaria) ---
    m = re.search(r"T[EÉ]RMINO DE DURACI[OÓ]N\s*\n?(.+?)(?:\n[A-Z]{4,}|\Z)", texto_completo, re.DOTALL)
    if m:
        texto_duracion = " ".join(m.group(1).split())[:300]
        disuelta = bool(re.search(r"\bse encuentra disuelta\b", texto_duracion, re.IGNORECASE)) \
            and not re.search(r"no se encuentra disuelta", texto_duracion, re.IGNORECASE)
        campo("termino_duracion_texto", texto_duracion, "B", 0.85, "vigencia_societaria")
        campo("sociedad_disuelta", disuelta, "A", 0.9, "vigencia_societaria")

    # --- CIIU ---
    m = re.search(r"Actividad principal C[oó]digo CIIU\s*:?\s*([A-Z]?\d{4})", texto_completo)
    if m:
        campo("ciiu_principal", m.group(1), "B", 0.85, "ciiu")
    m = re.search(r"Actividad secundaria C[oó]digo CIIU\s*:?\s*([A-Z]?\d{4})", texto_completo)
    if m:
        campo("ciiu_secundaria", m.group(1), "B", 0.8, "ciiu")

    # --- Tamaño empresarial + ingresos ---
    # \s+ entre cada palabra del ancla (no espacios literales): en el
    # certificado real de Bogotá esta frase queda partida por un salto de
    # línea justo entre "tamaño" y "de la empresa es" por el ajuste de
    # párrafo — con espacios literales el patrón no calzaba y el campo
    # quedaba vacío para esa Cámara de Comercio.
    m = re.search(r"el\s+tama[ñn]o\s+de\s+la\s+empresa\s+es\s+([A-ZÁÉÍÓÚÑa-záéíóúñ ]+?)[\.\n]", texto_completo)
    if m:
        campo("tamano_empresa", m.group(1).strip().upper(), "B", 0.85, "tamano_empresa")
    m = re.search(r"Ingresos por actividad ordinaria\s*:?\s*\$\s*([\d\.,]+)", texto_completo)
    if m:
        campo("ingresos_actividad_ordinaria", m.group(1), "B", 0.85, "tamano_empresa")

    # --- Capital (agregado; SAS no reporta socios individuales aquí, ver
    # limitaciones conocidas del módulo) ---
    for etiqueta, nombre in [
        ("CAPITAL AUTORIZADO", "capital_autorizado"),
        ("CAPITAL SUSCRITO", "capital_suscrito"),
        ("CAPITAL PAGADO", "capital_pagado"),
    ]:
        m = re.search(re.escape(etiqueta) + r"\s*\*\s*Valor\s*:?\s*\$\s*([\d\.,]+)", texto_completo)
        if m:
            campo(nombre, m.group(1), "B", 0.85, "capital")

    # --- Situación de control / grupo empresarial (relevante para
    # beneficiario final / GAFI — no estaba en el alcance original de la
    # ficha 2.1.2, se agrega tras validar contra el certificado real de la Empresa E,
    # que reporta matriz extranjera) ---
    m = re.search(
        r"SITUACI[OÓ]N DE CONTROL Y/O GRUPO EMPRESARIAL.*?comunic[oó] la sociedad matr[ií]z:\s*"
        r"[-\s]*(.+?)\n\s*Domicilio:\s*(.+?)\n",
        texto_completo, re.DOTALL,
    )
    if m:
        campo("sociedad_matriz", m.group(1).strip(), "B", 0.8, "situacion_control")
        campo("sociedad_matriz_domicilio", m.group(2).strip(), "B", 0.8, "situacion_control")
        r["advertencias"].append(
            "Se detectó situación de control / grupo empresarial — relevante para beneficiario "
            "final y análisis de riesgo GAFI/GAFILAT, requiere revisión de la cadena societaria."
        )

    # --- Representantes legales (tabla "CARGO NOMBRE IDENTIFICACION") ---
    r["representantes"] = _parsear_representantes_legales(texto_completo)

    # --- Revisores fiscales (tabla, opcional) ---
    r["revisores_fiscales"] = _parsear_revisores_fiscales(texto_completo)
    if r["revisores_fiscales"]:
        r["advertencias"].append(
            "Revisor(es) fiscal(es) detectado(s) (categoría C-opcional): el nombre puede salir "
            "truncado por el envoltorio de tabla angosta — confirmar contra el documento si el "
            "formulario de la empresa llega a requerir este campo."
        )

    return r

# Cargos conocidos (casos reales de prueba), ordenados del más largo al más
# corto para que la coincidencia por prefijo se quede con el más específico
# ("Suplente Del Gerente" antes que "Gerente").
_CARGOS_CONOCIDOS = sorted([
    "Gerente General", "Suplente Del Gerente", "Suplente del Gerente",
    "Representante Legal Suplente", "Representante Legal Principal",
    "Representante Legal", "Presidente Suplente", "Presidente",
    "Gerente", "Suplente",
], key=len, reverse=True)

_PATRON_ID_REPRESENTANTE = re.compile(r"(C\.C\.|N\.I\.T\.)\s*No\.?\s*([\d\.]+)")


def _extraer_cargo_nombre(texto_fila, id_match):
    """A partir del texto de una fila de UNA sola línea (ya con el fragmento
    de identificación localizado) separa cargo (prefijo conocido) de nombre
    (el resto)."""
    texto_sin_id = (texto_fila[:id_match.start()] + texto_fila[id_match.end():]).strip()
    texto_sin_id = " ".join(texto_sin_id.split())
    for cargo in _CARGOS_CONOCIDOS:
        if texto_sin_id.upper().startswith(cargo.upper()):
            nombre = texto_sin_id[len(cargo):].strip()
            return cargo, nombre
    # Cargo no reconocido: no se puede separar con confianza de dónde
    # termina el cargo y empieza el nombre — se devuelve el bloque crudo.
    return None, texto_sin_id


def _extraer_cargo_nombre_dos_lineas(linea1_sin_id, linea2):
    """
    Caso de tabla angosta (documento real de Bogotá): cargo y nombre quedan
    intercalados entre 2 líneas físicas, ej.:
        línea1 (sin id): "Suplente Del Luis Gabriel"
        línea2:          "Gerente Castellanos Marin"
    donde cargo = "Suplente Del" + "Gerente" = "Suplente Del Gerente" (SÍ
    está en _CARGOS_CONOCIDOS) y nombre = "Luis Gabriel" + "Castellanos
    Marin". Solo se acepta una división cuando el cargo reconstruido calza
    exactamente con un cargo conocido partido en un punto de palabra — si
    ningún cargo conocido calza así, se prefiere NO adivinar.
    """
    palabras1 = linea1_sin_id.split()
    palabras2 = linea2.split()
    for cargo in _CARGOS_CONOCIDOS:
        palabras_cargo = cargo.upper().split()
        for k in range(1, len(palabras_cargo)):
            prefijo, sufijo = palabras_cargo[:k], palabras_cargo[k:]
            if ([p.upper() for p in palabras1[:len(prefijo)]] == prefijo
                    and [p.upper() for p in palabras2[:len(sufijo)]] == sufijo):
                nombre = " ".join(palabras1[len(prefijo):] + palabras2[len(sufijo):])
                return cargo, nombre.strip()
    return None, None


def _parsear_representantes_legales(texto_completo):
    """
    Extrae la tabla bajo 'REPRESENTANTES LEGALES'. El layout de esta tabla en
    el PDF varía entre Cámaras de Comercio: a veces cargo+nombre+
    identificación caben en una sola línea de texto extraído (Montería), y a
    veces la columna es angosta y el cargo/nombre se envuelven en 2 líneas,
    con la identificación apareciendo a mitad de fila (Bogotá) — ej. real:
        "Suplente Del Luis Gabriel C.C. No. 10000002"
        "Gerente Castellanos Marin"
    (cargo = "Suplente Del" + "Gerente", nombre = "Luis Gabriel" +
    "Castellanos Marin"). Se resuelve armando cada fila lógica a partir de
    la línea que trae el número de identificación más, si existe, la línea
    siguiente — salvo que esa línea siguiente ya sea narrativa ("Por Acta/
    Escritura...") o un nuevo encabezado de sección.
    """
    representantes = []
    bloque_m = re.search(
        r"REPRESENTANTES LEGALES\s*\n(.+?)(?=\nREFORMAS DE ESTATUTOS|\nREVISORES FISCALES|\nPODERES|\Z)",
        texto_completo, re.DOTALL,
    )
    if not bloque_m:
        return representantes

    # Líneas narrativas del acta de designación ("Por Acta...", "inscrita el
    # ... con el No. ... del Libro IX", "..., se designó a:") nunca son parte
    # de la fila cargo/nombre/identificación — se descartan antes de agrupar
    # filas, si no contaminan la línea de continuación de una fila de verdad.
    _PATRON_NARRATIVA = re.compile(
        r"^Por\s|inscrit|designó|designo|Libro IX|C[aá]mara de Comercio",
        re.IGNORECASE,
    )
    lineas = [l.strip() for l in bloque_m.group(1).split("\n") if l.strip()]
    lineas = [l for l in lineas if not re.match(r"^CARGO\s+NOMBRE\s+IDENTIFICACI[OÓ]N$", l)
              and not _PATRON_NARRATIVA.search(l)]

    i = 0
    while i < len(lineas):
        id_match = _PATRON_ID_REPRESENTANTE.search(lineas[i])
        if not id_match:
            i += 1
            continue
        linea_sin_id = (lineas[i][:id_match.start()] + lineas[i][id_match.end():]).strip()
        linea_sin_id = " ".join(linea_sin_id.split())
        cargo, nombre = None, None
        consumida_siguiente = False

        # Intento 1: cargo/nombre partidos entre esta línea y la siguiente
        # (tabla angosta) — se prueba primero porque un cargo corto que
        # calce solo con la línea actual (ej. "Suplente") puede en realidad
        # ser el inicio de un cargo compuesto que continúa en la línea
        # siguiente (ej. "Suplente Del Gerente"); solo se acepta si la
        # línea siguiente es corta (probable columna angosta, no narrativa).
        if i + 1 < len(lineas) and len(lineas[i + 1].split()) <= 5:
            cargo, nombre = _extraer_cargo_nombre_dos_lineas(linea_sin_id, lineas[i + 1])
            if cargo:
                consumida_siguiente = True

        # Intento 2: cargo completo cabe en la misma línea que el id.
        if cargo is None:
            cargo, nombre = _extraer_cargo_nombre(lineas[i], id_match)

        rep = {
            "cargo": cargo, "nombre": nombre,
            "tipo_documento": id_match.group(1).replace(".", ""),
            "numero_identificacion": _solo_digitos(id_match.group(2)),
            "categoria": "B", "confianza": 0.85 if cargo else 0.5,
        }
        if not cargo:
            rep["nombre_o_cargo_sin_separar"] = linea_sin_id
            rep["_advertencia"] = (
                "Cargo no reconocido entre los prefijos conocidos — no se pudo separar "
                "con confianza de dónde termina el cargo y empieza el nombre. Revisar manualmente."
            )
        representantes.append(rep)
        i += 2 if consumida_siguiente else 1

    if not representantes:
        representantes.append({
            "_advertencia": "No se pudo parsear la tabla de representantes legales con los "
                             "patrones conocidos (posible layout nuevo) — revisar manualmente.",
            "bloque_crudo": " ".join(bloque_m.group(1).split())[:400],
            "categoria": "B", "confianza": 0.0,
        })
    return representantes


def _parsear_revisores_fiscales(texto_completo):
    """
    Tabla opcional 'REVISORES FISCALES'. El revisor puede ser persona
    jurídica (identificado con N.I.T.) o persona natural (identificado con
    C.C. + Tarjeta Profesional T.P.) — ambos casos se vieron en el
    documento real de prueba (Empresa E: firma auditora como jurídica, luego personas
    naturales como principal/suplente).

    LIMITACIÓN CONOCIDA: en el documento real de prueba esta tabla envuelve
    cargo/nombre en hasta 3 líneas físicas (más que la tabla de
    representantes, que envuelve en 2) — por ejemplo "FIRMA AUDITORA SINTETICA Y" /
    "ASOCIADOS SAS" quedan en líneas distintas. No se implementó el mismo
    divisor de líneas usado para representantes porque el revisor fiscal es
    categoría C-opcional (ficha 2.1.2: "solo relevante si el formulario de
    la empresa lo solicita explícitamente") — el nombre puede salir
    truncado y debe tratarse siempre como low-confidence / a confirmar
    manualmente si el formulario llega a necesitarlo.
    """
    revisores = []
    bloque_m = re.search(
        r"REVISORES?\s+FISCALES?\s*\n(.+?)(?=\nPODERES|\nREFORMAS DE ESTATUTOS|\Z)",
        texto_completo, re.DOTALL,
    )
    if not bloque_m:
        return revisores
    bloque = " ".join(bloque_m.group(1).split())

    patron = re.compile(
        r"(Revisor Fiscal[A-Za-zÁÉÍÓÚÑáéíóúñ ]*?)\s+"
        r"([A-ZÁÉÍÓÚÑa-záéíóúñ\. ]+?)\s+"
        r"(N\.I\.T\.|C\.C\.)\s*No\.?\s*([\d\.]+)"
    )
    for m in patron.finditer(bloque):
        revisores.append({
            "cargo": m.group(1).strip(),
            "nombre": m.group(2).strip(),
            "tipo_documento": m.group(3).replace(".", ""),
            "numero_identificacion": _solo_digitos(m.group(4)),
            "categoria": "C-opcional", "confianza": 0.5,
            "_nota": "nombre puede estar truncado por envoltorio de tabla — ver limitaciones",
        })
    return revisores

# =====================================================================
# ORQUESTADOR
# =====================================================================

def extraer_camara_comercio(pdf_path, politica_vigencia=POLITICA_VIGENCIA_RECHAZAR, fecha_referencia=None):
    """
    Igual que extraer_rut: distingue archivo protegido con contraseña
    (bloqueo inmediato) de archivo corrupto (error técnico). El escenario
    "Cámara de Comercio escaneada" (OCR) queda pendiente — no se ha
    calibrado contra ninguna muestra real todavía (ver limitaciones).
    """
    import pdfplumber
    from pdfplumber.utils.exceptions import PdfminerException

    try:
        with pdfplumber.open(pdf_path) as pdf:
            paginas = [(p.extract_text() or "") for p in pdf.pages]
    except PdfminerException as e:
        causa_original = e.args[0] if e.args else None
        if type(causa_original).__name__ == "PDFPasswordIncorrect":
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
        return {
            "archivo": pdf_path,
            "estado": "ERROR",
            "motivo_bloqueo": "archivo_no_procesable",
            "mensaje_usuario": "El archivo no pudo abrirse como PDF válido. Verifique el archivo y cárguelo nuevamente.",
            "detalle_tecnico": str(causa_original),
        }

    if not paginas or len(paginas[0].strip()) < 200:
        return {
            "archivo": pdf_path,
            "estado": "PENDIENTE_OCR",
            "mensaje_usuario": (
                "El documento parece ser un escaneo (sin texto extraíble). El escenario OCR "
                "para Cámara de Comercio aún no está calibrado — requiere digitación manual "
                "mientras se consigue una muestra real para calibrarlo."
            ),
        }

    texto_completo = "\n".join(paginas)

    pais_extranjero = detectar_pais_extranjero(texto_completo, zona="camara")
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
    # No todo certificado de existencia y representación legal colombiano lo
    # emite una Cámara de Comercio: las entidades vigiladas por la
    # Superintendencia Financiera (bancos, compañías de financiamiento como
    # Empresa D, etc.) reciben el suyo de esa Superintendencia, con un formato
    # distinto pero igual de válido y 100% colombiano — confirmado contra un
    # documento real. Rechazar solo por no decir "Cámara de Comercio" habría
    # descartado por error ese caso.
    texto_lower = texto_completo.lower()
    marcadores_validez = [
        "cámara de comercio", "camara de comercio",
        "superintendencia financiera", "superintendencia de sociedades",
    ]
    if not any(m in texto_lower for m in marcadores_validez):
        return {
            "archivo": pdf_path,
            "estado": "DOCUMENTO_NO_VALIDO",
            "mensaje_usuario": (
                "El documento no parece ser un certificado de existencia y representación "
                "legal colombiano (no se encontró ningún encabezado esperado: Cámara de "
                "Comercio o Superintendencia). Verifique que cargó el archivo correcto."
            ),
        }
    resultado = {"archivo": pdf_path, "estado": "OK", "num_paginas": len(paginas)}
    resultado.update(parsear_camara_comercio(texto_completo) if fecha_referencia is None
                     else parsear_camara_comercio(texto_completo, fecha_referencia))

    # Reglas BLOQUEANTES (ficha 1.1 y 2.1.2): a diferencia del RUT, donde la
    # vigencia queda embebida en el resultado para que el Módulo 1 decida, el
    # negocio pidió explícitamente que un certificado vencido o sin renovar
    # se RECHACE aquí mismo, mostrando el motivo — no basta con reportarlo.
    razones_rechazo = []
    vigencia = resultado.get("vigencia") or {}
    if vigencia.get("vigente") is False:
        razones_rechazo.append(
            f"El certificado tiene {vigencia['dias_transcurridos']} días desde su expedición "
            f"(máximo permitido: {vigencia['limite_dias']} días) — documento vencido."
        )
    renovacion = resultado.get("ultimo_ano_renovado_vigente") or {}
    if renovacion.get("al_dia") is False:
        razones_rechazo.append(renovacion.get("motivo") or "El último año renovado no está al día.")

    if razones_rechazo:
        aplicar_politica_vigencia(
            resultado, "vigencia_o_renovacion_no_cumple",
            (
                "El certificado de Cámara de Comercio no cumple las reglas de vigencia y debe "
                "reemplazarse por uno actualizado. " + " ".join(razones_rechazo)
            ),
            (
                "El certificado de Cámara de Comercio no cumple las reglas de vigencia: el "
                "trámite continúa, pero queda en revisión humana obligatoria. "
                + " ".join(razones_rechazo)
            ),
            politica_vigencia,
        )

    return resultado

def cruzar_rut_camara_comercio(resultado_rut, resultado_cc):
    """
    Regla BLOQUEANTE (ficha 2.1.2, regla 1 — primer recorte del Módulo 3):
    el RUT y la Cámara de Comercio deben corresponder al mismo tercero. Si
    el NIT no coincide, no es una simple discrepancia de dato — es evidencia
    de que se cargaron documentos de dos empresas distintas, así que el
    trámite se rechaza, no se marca solo como observación para revisión.

    Solo aplica cuando la Cámara de Comercio fue aportada: para persona
    natural es opcional (ficha 1.1) — si `resultado_cc` es None, no hay
    nada que cruzar y no debe bloquear el trámite.
    """
    if resultado_cc is None:
        return {"aplica": False, "motivo": "No se aportó Cámara de Comercio (opcional para persona natural)."}

    nit_rut = (resultado_rut.get("campos", {}).get("nit") or {}).get("valor")
    nit_cc = (resultado_cc.get("campos", {}).get("nit") or {}).get("valor")
    if not nit_rut or not nit_cc:
        return {
            "aplica": True, "coincide": None,
            "motivo": "No se pudo comparar: falta el NIT extraído de alguno de los dos documentos.",
            "nit_rut": nit_rut, "nit_camara_comercio": nit_cc,
        }

    coincide = nit_rut == nit_cc
    return {
        "aplica": True,
        "coincide": coincide,
        "nit_rut": nit_rut,
        "nit_camara_comercio": nit_cc,
        "estado": "OK" if coincide else "RECHAZADO",
        "mensaje_usuario": None if coincide else (
            f"El NIT del RUT ({nit_rut}) no coincide con el NIT de la Cámara de Comercio "
            f"({nit_cc}) — no corresponden al mismo tercero. El trámite se rechaza; verifique "
            "que ambos documentos pertenezcan a la misma empresa."
        ),
    }
