# -*- coding: utf-8 -*-
"""
Generador de documentos SINTÉTICOS para probar el prototipo (por ejemplo, en Colab) sin usar documentos reales.

Produce, para cada tercero ficticio, un RUT, un certificado de la cámara de comercio (solo personas jurídicas) y una
certificación bancaria, en PDF con texto, más un archivo `verdad.json` con los valores que el prototipo debería extraer.
Con `--degradar` también se generan versiones sin texto (imagen) que simulan un escaneo o una fotografía.

Nada de lo que se genera es real: nombres de listas genéricas, números aleatorios, correos del dominio reservado
`ejemplo.test` y NIT con dígito de verificación válido solo para que el caso sea consistente. Cada página lleva al pie
la leyenda «Documento sintético de prueba, sin valor legal».

Los documentos imitan el TEXTO que leen los extractores del proyecto, no el aspecto de los formularios oficiales, y se
validan haciendo la ida y vuelta (`--verificar`): se generan, se extraen y se comparan con la verdad conocida. No hay
garantía de que reproduzcan todos los diseños reales; la distribución de formatos de los documentos reales se conoce
solo por el muestreo (scripts/muestreo_formato.py).

Uso:
    python scripts/generar_documentos_sinteticos.py --semilla 7 --cantidad 10 --salida sinteticos
    python scripts/generar_documentos_sinteticos.py --semilla 7 --cantidad 10 --salida sinteticos --verificar
    python scripts/generar_documentos_sinteticos.py --semilla 7 --cantidad 5 --salida sinteticos --degradar escaneo
"""
import argparse
import io
import json
import os
import random
import sys
from datetime import datetime, timedelta

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
sys.path.insert(0, os.path.join(RAIZ, "src"))
sys.path.insert(0, AQUI)

from casos_sembrados import NOMBRES, APELLIDOS, _cedula, _nit, _partes_100  # noqa: E402
from idp_terceros.rut import CATALOGO_RESPONSABILIDADES, calcular_dv_nit  # noqa: E402

LEYENDA = "Documento sintético de prueba, sin valor legal."
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
         "noviembre", "diciembre"]
CIUDADES = [
    # nombre, departamento, código departamento, código ciudad, seccional de la DIAN
    ("Bogotá, D.C.", "Bogotá D.C.", "1 1", "0 0 1", "Impuestos y Aduanas de Bogotá"),
    ("Medellín", "Antioquia", "0 5", "0 0 1", "Impuestos y Aduanas de Medellín"),
    ("Cali", "Valle del Cauca", "7 6", "0 0 1", "Impuestos y Aduanas de Cali"),
]
RESPONSABILIDADES_JURIDICA = [("05", "07", "42", "48"), ("05", "07", "42", "48", "52"), ("04", "07", "42")]
RESPONSABILIDADES_NATURAL = [("05", "49"), ("05", "48")]
CARGOS_CC = ["Gerente General", "Representante Legal", "Presidente"]
CARGO_SUPLENTE = "Suplente Del Gerente"
BANCOS = [("Bancolombia", 1), ("Davivienda", 2), ("Banco de Bogotá", 3)]


# =====================================================================
# Escritor mínimo de PDF con texto (sin dependencias)
# =====================================================================
def _escapar(linea):
    datos = linea.encode("cp1252", errors="replace")
    return datos.replace(b"\\", b"\\\\").replace(b"(", b"\\(").replace(b")", b"\\)")


def escribir_pdf(paginas, ruta, titulo="Documento sintético de prueba", tam=9.0, interlineado=13.0, leyenda=None,
                 autoajuste=False):
    """Cada página es una lista de líneas. Una línea de texto por línea del PDF, de modo que `extract_text()` las
    devuelva tal cual. Con `autoajuste`, el tamaño y el interlineado se reducen en las páginas con muchas líneas para
    que todas queden dentro de la página."""
    leyenda = LEYENDA if leyenda is None else leyenda
    objetos = []

    def nuevo(contenido):
        objetos.append(contenido)
        return len(objetos)

    nuevo(b"")  # 1 catálogo (se completa al final)
    nuevo(b"")  # 2 páginas (se completa al final)
    fuente = nuevo(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>")
    ids_paginas = []
    for lineas in paginas:
        lineas = list(lineas) + ["", leyenda]
        tam_p, inter_p = tam, interlineado
        if autoajuste and len(lineas) * interlineado > 780:
            inter_p = 780.0 / len(lineas)
            tam_p = max(3.5, round(inter_p * 0.7, 2))
        partes = [b"BT", f"/F1 {tam_p} Tf".encode(), f"{inter_p:.3f} TL".encode(), b"40 810 Td"]
        for linea in lineas:
            partes.append(b"(" + _escapar(linea) + b") Tj T*")
        partes.append(b"ET")
        flujo = b"\n".join(partes)
        contenido = nuevo(b"<< /Length " + str(len(flujo)).encode() + b" >>\nstream\n" + flujo + b"\nendstream")
        pagina = nuevo(("<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 %d 0 R >> >> "
                        "/Contents %d 0 R >>" % (fuente, contenido)).encode())
        ids_paginas.append(pagina)
    info = nuevo(b"<< /Title (" + _escapar(titulo) + b") /Producer (Generador sintetico) >>")
    objetos[0] = b"<< /Type /Catalog /Pages 2 0 R >>"
    objetos[1] = ("<< /Type /Pages /Kids [%s] /Count %d >>" % (" ".join(f"{i} 0 R" for i in ids_paginas),
                                                                len(ids_paginas))).encode()
    salida = io.BytesIO()
    salida.write(b"%PDF-1.4\n")
    posiciones = []
    for n, cuerpo in enumerate(objetos, 1):
        posiciones.append(salida.tell())
        salida.write(f"{n} 0 obj\n".encode() + cuerpo + b"\nendobj\n")
    inicio_xref = salida.tell()
    salida.write(f"xref\n0 {len(objetos) + 1}\n".encode() + b"0000000000 65535 f \n")
    for p in posiciones:
        salida.write(f"{p:010d} 00000 n \n".encode())
    salida.write(("trailer\n<< /Size %d /Root 1 0 R /Info %d 0 R >>\nstartxref\n%d\n%%%%EOF\n"
                  % (len(objetos) + 1, info, inicio_xref)).encode())
    with open(ruta, "wb") as f:
        f.write(salida.getvalue())


# =====================================================================
# Datos del tercero ficticio (la verdad)
# =====================================================================
def _espaciado(texto):
    return " ".join(str(texto))


def _fecha_larga(fecha):
    return f"{fecha.day} de {MESES[fecha.month - 1]} de {fecha.year}"


def _persona(rng):
    nombres = f"{rng.choice(NOMBRES)} {rng.choice(NOMBRES)}"
    apellidos = f"{rng.choice(APELLIDOS)} {rng.choice(APELLIDOS)}"
    return {"nombres": nombres, "apellidos": apellidos,
            "orden_rut": f"{apellidos} {nombres}", "orden_cc": f"{nombres} {apellidos}".title()}


def crear_tercero(rng, indice, hoy, tipo=None, max_antiguedad_dias=20):
    tipo = tipo or ("juridica" if rng.random() < 0.8 else "natural")
    ciudad = rng.choice(CIUDADES)
    t = {"codigo": f"SYN-{indice:04d}", "tipo_persona": tipo, "ciudad": ciudad[0], "departamento": ciudad[1],
         "cod_departamento": ciudad[2], "cod_ciudad": ciudad[3], "seccional": ciudad[4],
         "direccion": f"CALLE {rng.randint(1, 170)} # {rng.randint(1, 99)}-{rng.randint(1, 99)} OFICINA {rng.randint(100, 999)}",
         "correo": "contacto%s@ejemplo.test" % "".join(rng.choice("abcdefghijklmnopqrstuvwxyz0123456789") for _ in range(8)), "telefono": "3" + "".join(rng.choice("0123456789") for _ in range(9)),
         "ciiu": rng.choice(["6411", "4210", "6110", "5229", "0111", "1020", "4641"]),
         "fecha_rut": hoy - timedelta(days=rng.randint(0, 60)),
         "fecha_cc": hoy - timedelta(days=rng.randint(0, max_antiguedad_dias)),
         "fecha_cb": hoy - timedelta(days=rng.randint(0, max_antiguedad_dias)),
         "formulario": "14" + "".join(rng.choice("0123456789") for _ in range(9)),
         "representantes": [], "socios": []}
    if tipo == "juridica":
        base, dv = _nit(rng)
        t.update(nit=base, dv=dv, razon_social=f"EMPRESA SINTETICA {rng.choice(APELLIDOS)} S.A.S.",
                 responsabilidades=list(rng.choice(RESPONSABILIDADES_JURIDICA)))
        for i in range(rng.randint(1, 3)):
            p = _persona(rng)
            p.update(numero=_cedula(rng), cargo_cc=(rng.choice(CARGOS_CC) if i == 0 else CARGO_SUPLENTE),
                     tipo_representacion="Representante legal principal" if i == 0 else "Representante legal suplente",
                     tipo_doc="13")
            t["representantes"].append(p)
        n_socios = rng.randint(0, 3)
        for pct in (_partes_100(rng, n_socios) if n_socios else []):
            if rng.random() < 0.3:
                b, d = _nit(rng)
                t["socios"].append({"codigo": "31", "numero": b, "dv": d, "nombre": f"EMPRESA SINTETICA {rng.choice(APELLIDOS)} S.A.S.",
                                    "porcentaje": pct})
            else:
                p = _persona(rng)
                t["socios"].append({"codigo": "13", "numero": _cedula(rng), "dv": None, "nombre": p["orden_rut"],
                                    "porcentaje": pct})
        t["titular"], t["tipo_id_titular"], t["id_titular"] = t["razon_social"], "NIT", t["nit"]
    else:
        p = _persona(rng)
        cedula = _cedula(rng)
        t.update(nit=cedula, dv=str(calcular_dv_nit(cedula)), nombre_completo=p["orden_rut"], cedula=cedula,
                 responsabilidades=list(rng.choice(RESPONSABILIDADES_NATURAL)))
        t["titular"], t["tipo_id_titular"], t["id_titular"] = p["orden_cc"].upper(), "CC", cedula
    t["banco"], t["plantilla_banco"] = rng.choice(BANCOS)
    t["tipo_cuenta"] = rng.choice(["CUENTA_AHORROS", "CUENTA_CORRIENTE"])
    t["numero_cuenta"] = "".join(rng.choice("0123456789") for _ in range(rng.randint(10, 16)))
    t["fecha_apertura"] = hoy - timedelta(days=rng.randint(400, 3000))
    t["id_con_dv_en_banco"] = rng.random() < 0.4
    t["tamano_empresa"] = rng.choice(["MICRO EMPRESA", "PEQUEÑA EMPRESA", "MEDIANA EMPRESA"])
    t["matricula"] = "".join(rng.choice("0123456789") for _ in range(8))
    t["fecha_matricula"] = hoy - timedelta(days=rng.randint(700, 5000))
    t["codigo_verificacion"] = "".join(rng.choice("ABCDEFGHJKLMNPQRSTUVWXYZ23456789") for _ in range(10))
    t["formato_fecha_cc"] = rng.choice(["numerico", "texto"])
    return t


# =====================================================================
# Texto de cada documento
# =====================================================================
def paginas_rut(t, hoy):
    juridica = t["tipo_persona"] == "juridica"
    digitos = t["nit"] + t["dv"]
    p1 = ["Formulario del Registro Único Tributario", "Hoja principal",
          "IDENTIFICACIÓN",
          "2. Concepto 0 1 Inscripción",
          f"4. Número de formulario {t['formulario']}",
          "5. Número de Identificación Tributaria (NIT) 6. DV 12. Dirección seccional",
          f"{_espaciado(digitos)} {t['seccional']} 1 1",
          "24. Tipo de contribuyente"]
    if juridica:
        p1 += ["Persona jurídica 1", "35. Razón social", t["razon_social"]]
    else:
        p1 += ["25. Tipo de documento 26. Número de identificación 27. Fecha expedición",
               f"Persona natural o sucesión ilíquida 1 Cédula de Ciudadanía 1 3 {_espaciado(t['cedula'])}",
               "31. Primer apellido 32. Segundo apellido 33. Primer nombre 34. Otros nombres", t["nombre_completo"]]
    p1 += ["UBICACIÓN", "38. País 39. Departamento 40. Ciudad/Municipio",
           f"COLOMBIA 1 6 9 {t['departamento']} {t['cod_departamento']} {t['ciudad']} {t['cod_ciudad']}",
           "41. Dirección principal", t["direccion"],
           f"42. Correo electrónico {t['correo']}",
           f"44. Teléfono 1 {t['telefono']} 45. Teléfono 2",
           "CLASIFICACIÓN",
           "46. Código 47. Fecha inicio actividad",
           f"{_espaciado(t['ciiu'])} {_espaciado('20150123')}",
           "53. Código"]
    p1 += [f"{c}- {CATALOGO_RESPONSABILIDADES[c]}" for c in t["responsabilidades"]]
    p1 += ["Usuarios aduaneros Exportadores",
           f"Fecha generación documento PDF: {t['fecha_rut'].strftime('%d-%m-%Y')} 03:45:12 PM"]
    paginas = [p1]
    if not juridica:
        return paginas
    paginas.append(["Hoja 2", "Vigencia y composición del capital", "80. Desde 2 0 1 5 0 1 2 3",
                    "81. Hasta 9 9 9 9 1 2 3 1 87. Extranjero privado 0 %",
                    "82. Nacional 1 0 0 % 83. Nacional público 0 % 84. Nacional privado 1 0 0 % "
                    "85. Extranjero 0 % 86. Extranjero público 0 %"])
    h3 = ["Hoja 3", "Representación"]
    for r in t["representantes"]:
        h3 += ["98. Representación",
               f"{r['tipo_representacion']} 1 5 2 0 1 5 0 1 2 3",
               "100. Tipo de documento 101. Número de identificación 102. DV",
               f"Cédula de Ciudadanía 1 3 {_espaciado(r['numero'])}",
               "104. Primer apellido 105. Segundo apellido 106. Primer nombre 107. Otros nombres",
               r["orden_rut"],
               "108. Número de Identificación Tributaria (NIT) 109. DV"]
    paginas.append(h3)
    if t["socios"]:
        h4 = ["Hoja 4", "Socios y/o Miembros de Juntas Directivas, Consorcios, Uniones Temporales"]
        for s in t["socios"]:
            tipo = "NIT" if s["codigo"] == "31" else "Cédula de Ciudadanía"
            ident = s["numero"] + (s["dv"] or "")
            h4 += ["111. Tipo de documento 112. Número de identificación 113. DV 118. País",
                   f"{tipo} {_espaciado(s['codigo'])} {_espaciado(ident)} COLOMBIA 1 6 9",
                   "119. Razón social", s["nombre"],
                   "120. Valor capital 121. % Participación",
                   "5,000,000 %.2f" % s["porcentaje"]]
        paginas.append(h4)
    return paginas


def _numero_con_puntos(numero, con_puntos):
    if not con_puntos:
        return numero
    s, partes = str(numero), []
    while s:
        partes.insert(0, s[-3:])
        s = s[:-3]
    return ".".join(partes)


def paginas_camara(t, hoy, rng):
    if t["formato_fecha_cc"] == "numerico":
        linea_exp = f"Fecha expedición: {t['fecha_cc'].strftime('%d/%m/%Y')} - 10:21:07"
    else:
        linea_exp = f"Fecha Expedición: {_fecha_larga(t['fecha_cc'])} Hora: 16:12:25"
    lineas = [f"Cámara de Comercio de {t['ciudad'].split(',')[0]}",
              "CERTIFICADO DE EXISTENCIA Y REPRESENTACIÓN LEGAL", linea_exp,
              f"CÓDIGO DE VERIFICACIÓN {t['codigo_verificacion']}",
              f"Razón Social: {t['razon_social']}",
              f"Nit: {t['nit']}-{t['dv']}",
              f"Domicilio principal: {t['ciudad']}",
              f"Matrícula No. {t['matricula']}",
              f"Fecha de matrícula: {_fecha_larga(t['fecha_matricula'])}",
              f"Último año renovado: {hoy.year}",
              f"Fecha de renovación: {_fecha_larga(hoy - timedelta(days=rng.randint(30, 200)))}",
              "TÉRMINO DE DURACIÓN",
              "La sociedad no se encuentra disuelta y su duración es indefinida.",
              "ACTIVIDAD ECONÓMICA",
              f"Actividad principal Código CIIU: {t['ciiu']}",
              f"De acuerdo con el decreto vigente, el tamaño de la empresa es {t['tamano_empresa']}.",
              "Ingresos por actividad ordinaria: $ 1.234.567.890",
              "CAPITAL AUTORIZADO * Valor: $ 100.000.000",
              "REPRESENTANTES LEGALES", "CARGO NOMBRE IDENTIFICACIÓN"]
    con_puntos = rng.random() < 0.5
    for r in t["representantes"]:
        lineas.append(f"{r['cargo_cc']} {r['orden_cc']} C.C. No. {_numero_con_puntos(r['numero'], con_puntos)}")
    lineas += ["REFORMAS DE ESTATUTOS", "Ninguna reforma registrada en este documento sintético."]
    return [lineas]


def paginas_certificacion(t, hoy):
    ident = t["id_titular"]
    ident_texto = _numero_con_puntos(ident, False)
    if t["tipo_id_titular"] == "NIT" and t["id_con_dv_en_banco"]:
        ident_texto = ident + t["dv"]
    tipo_txt = "NIT" if t["tipo_id_titular"] == "NIT" else "C.C."
    producto = "Cuenta Corriente" if t["tipo_cuenta"] == "CUENTA_CORRIENTE" else "Cuenta de Ahorros"
    f_exp, f_ape = t["fecha_cb"], t["fecha_apertura"]
    ciudad = t["ciudad"].split(",")[0]
    if t["plantilla_banco"] == 1:  # estilo Bancolombia
        return [[f"{ciudad}, {_fecha_larga(f_exp)}", "A quien pueda interesar",
                 "Bancolombia S.A. se permite informar que",
                 f"{t['titular']} identificado(a) con {tipo_txt} {ident_texto}",
                 "tiene vigente a la fecha el siguiente producto:",
                 f"Producto {producto} Número {t['numero_cuenta']} Fecha de apertura: {_fecha_larga(f_ape)} Estado: Activa",
                 f"La presente certificación se expide a solicitud del interesado el día {_fecha_larga(f_exp)}."]]
    if t["plantilla_banco"] == 2:  # estilo Davivienda
        return [[f"{ciudad.upper()}, {t['departamento'].upper()}, {f_exp.strftime('%d/%m/%Y')}", "Davivienda",
                 "Hacemos constar que nuestro cliente",
                 f"{t['titular']} con {tipo_txt} {ident_texto}",
                 f"tiene una {producto.upper()} No. {t['numero_cuenta']} activa desde el {f_ape.strftime('%d/%m/%Y')}.",
                 f"Esta constancia se expide el {f_exp.strftime('%d/%m/%Y')}."]]
    tipo_b = "NIT" if t["tipo_id_titular"] == "NIT" else "Cédula de Ciudadanía"  # estilo Banco de Bogotá
    return [["Banco de Bogotá", "CERTIFICA Que",
             f"{t['titular']} identificado con {tipo_b} {ident_texto}",
             f"tiene con nosotros una {producto} número {t['numero_cuenta']}",
             f"Se expide en {ciudad} a solicitud del interesado el día {f_exp.day} del mes de {MESES[f_exp.month - 1]} "
             f"del año {f_exp.year}."]]


# =====================================================================
# Verdad conocida y generación
# =====================================================================
def verdad_de(t):
    v = {"codigo": t["codigo"], "tipo_persona": t["tipo_persona"], "nit": t["nit"], "dv": t["dv"],
         "nombre": t.get("razon_social") or t.get("nombre_completo"), "ciudad": t["ciudad"], "direccion": t["direccion"],
         "correo": t["correo"], "telefono": t["telefono"], "ciiu": t["ciiu"], "responsabilidades": t["responsabilidades"],
         "representantes": [{"numero": r["numero"], "nombre_rut": r["orden_rut"], "nombre_camara": r["orden_cc"],
                             "cargo_camara": r["cargo_cc"]} for r in t["representantes"]],
         "socios": [{"codigo": s["codigo"], "numero": s["numero"], "dv": s["dv"], "nombre": s["nombre"],
                     "porcentaje": s["porcentaje"]} for s in t["socios"]],
         "banco": t["banco"].upper(), "tipo_cuenta": t["tipo_cuenta"], "numero_cuenta": t["numero_cuenta"],
         "titular": t["titular"], "id_titular": t["id_titular"],
         "fecha_rut": t["fecha_rut"].strftime("%d-%m-%Y"), "fecha_camara": t["fecha_cc"].strftime("%d-%m-%Y"),
         "fecha_certificacion": t["fecha_cb"].strftime("%d-%m-%Y"), "tamano_empresa": t["tamano_empresa"]}
    return v


def generar(semilla, cantidad, carpeta, hoy=None, tipo=None, degradar=None):
    rng = random.Random(semilla)
    hoy = hoy or datetime.now()
    os.makedirs(carpeta, exist_ok=True)
    verdades = []
    for i in range(1, cantidad + 1):
        t = crear_tercero(rng, i, hoy, tipo=tipo)
        archivos = {}
        ruta = os.path.join(carpeta, f"{t['codigo']}_RUT.pdf")
        escribir_pdf(paginas_rut(t, hoy), ruta, "RUT sintético")
        archivos["rut"] = os.path.basename(ruta)
        if t["tipo_persona"] == "juridica":
            ruta = os.path.join(carpeta, f"{t['codigo']}_CAMARA.pdf")
            escribir_pdf(paginas_camara(t, hoy, rng), ruta, "Certificado sintético")
            archivos["camara"] = os.path.basename(ruta)
        ruta = os.path.join(carpeta, f"{t['codigo']}_BANCO.pdf")
        escribir_pdf(paginas_certificacion(t, hoy), ruta, "Certificación sintética")
        archivos["certificacion_bancaria"] = os.path.basename(ruta)
        if degradar:
            for clave, nombre in list(archivos.items()):
                destino = nombre.replace(".pdf", f"_{degradar}.pdf")
                degradar_pdf(os.path.join(carpeta, nombre), os.path.join(carpeta, destino), degradar, rng)
                archivos[clave + "_" + degradar] = destino
        v = verdad_de(t)
        v["archivos"] = archivos
        verdades.append(v)
    with open(os.path.join(carpeta, "verdad.json"), "w", encoding="utf-8") as f:
        json.dump({"semilla": semilla, "generado": hoy.strftime("%d-%m-%Y"), "terceros": verdades}, f,
                  ensure_ascii=False, indent=1)
    return verdades


# =====================================================================
# Versiones sin texto (escaneo / fotografía simulados)
# =====================================================================
def degradar_pdf(origen, destino, modo, rng, dpi=200):
    """Rasteriza el PDF y le aplica ruido, desenfoque, giro y compresión. El resultado no tiene capa de texto."""
    from PIL import Image, ImageFilter
    import numpy as np
    try:
        import pypdfium2 as pdfium
        pdf = pdfium.PdfDocument(origen)
        imagenes = [pdf[i].render(scale=dpi / 72).to_pil() for i in range(len(pdf))]
        pdf.close()
    except ImportError:
        from pdf2image import convert_from_path
        imagenes = convert_from_path(origen, dpi=dpi)
    salida = []
    for img in imagenes:
        img = img.convert("L")
        angulo = rng.uniform(-1.5, 1.5) if modo == "escaneo" else rng.uniform(-4.0, 4.0)
        img = img.rotate(angulo, expand=True, fillcolor=255, resample=Image.BICUBIC)
        img = img.filter(ImageFilter.GaussianBlur(0.7 if modo == "escaneo" else 1.2))
        a = np.asarray(img, dtype=np.float32)
        if modo == "foto":
            sombra = np.linspace(1.0, rng.uniform(0.6, 0.85), a.shape[1], dtype=np.float32)[None, :]
            a = a * sombra
        a = a + np.random.default_rng(rng.randrange(2 ** 32)).normal(0, 6 if modo == "escaneo" else 10, a.shape)
        a = np.clip(a, 0, 255).astype(np.uint8)
        img = Image.fromarray(a)
        buffer = io.BytesIO()
        img.save(buffer, "JPEG", quality=70 if modo == "escaneo" else 50)
        buffer.seek(0)
        salida.append(Image.open(buffer).convert("L"))
    salida[0].save(destino, "PDF", resolution=dpi, save_all=True, append_images=salida[1:])


# =====================================================================
# Ida y vuelta: extraer y comparar con la verdad
# =====================================================================
def _norm(texto):
    import unicodedata
    texto = unicodedata.normalize("NFKD", str(texto or ""))
    return " ".join("".join(c for c in texto if not unicodedata.combining(c)).upper().split())


def _digitos(texto):
    return "".join(c for c in str(texto or "") if c.isdigit())


def verificar(carpeta):
    """Corre los extractores sobre los PDF con texto y compara con `verdad.json`. Devuelve aciertos por campo."""
    from idp_terceros.rut import extraer_rut
    from idp_terceros.camara_comercio import extraer_camara_comercio
    from idp_terceros.certificacion_bancaria import extraer_certificacion_bancaria
    with open(os.path.join(carpeta, "verdad.json"), encoding="utf-8") as f:
        terceros = json.load(f)["terceros"]
    fallos, ok = [], {}

    def anotar(codigo, documento, campo, esperado, obtenido, iguales=None):
        acierto = (iguales(esperado, obtenido) if iguales else esperado == obtenido)
        clave = f"{documento}.{campo}"
        total, bien = ok.get(clave, (0, 0))
        ok[clave] = (total + 1, bien + (1 if acierto else 0))
        if not acierto:
            fallos.append({"tercero": codigo, "documento": documento, "campo": campo,
                           "esperado": esperado, "obtenido": obtenido})

    for v in terceros:
        c = v["codigo"]
        rut = extraer_rut(os.path.join(carpeta, v["archivos"]["rut"]))
        campos = rut.get("campos", {})

        def val(nombre):
            return (campos.get(nombre) or {}).get("valor")
        anotar(c, "rut", "estado", "OK", rut.get("estado"))
        anotar(c, "rut", "nit", v["nit"], val("nit"))
        anotar(c, "rut", "dv", v["dv"], val("dv"))
        anotar(c, "rut", "nombre", _norm(v["nombre"]), _norm(val("razon_social") or val("nombre_completo")))
        anotar(c, "rut", "tipo_persona", v["tipo_persona"], rut.get("tipo_persona"))
        anotar(c, "rut", "direccion", _norm(v["direccion"]), _norm(val("direccion_principal")))
        anotar(c, "rut", "ciudad", _norm(v["ciudad"]), _norm(val("ciudad")))
        anotar(c, "rut", "correo", v["correo"], val("correo_electronico"))
        anotar(c, "rut", "telefono", v["telefono"], val("telefono_1"))
        anotar(c, "rut", "ciiu", v["ciiu"], val("actividad_principal_codigo"))
        anotar(c, "rut", "responsabilidades", sorted(v["responsabilidades"]),
               sorted(r["codigo"] for r in rut.get("responsabilidades", [])))
        anotar(c, "rut", "vigencia", True, (rut.get("vigencia") or {}).get("vigente"))
        if v["tipo_persona"] == "juridica":
            anotar(c, "rut", "representantes_numeros", sorted(r["numero"] for r in v["representantes"]),
                   sorted(r.get("numero_identificacion") for r in rut.get("representantes", [])))
            anotar(c, "rut", "representantes_nombres", sorted(_norm(r["nombre_rut"]) for r in v["representantes"]),
                   sorted(_norm(r.get("nombre_completo")) for r in rut.get("representantes", [])))
            anotar(c, "rut", "socios_identificacion", sorted(s["numero"] + (s["dv"] or "") for s in v["socios"]),
                   sorted(s.get("identificacion_raw") for s in rut.get("socios", [])))
            anotar(c, "rut", "socios_porcentaje", sorted(f"{s['porcentaje']:.2f}" for s in v["socios"]),
                   sorted(s.get("porcentaje_participacion") for s in rut.get("socios", [])))
            cc = extraer_camara_comercio(os.path.join(carpeta, v["archivos"]["camara"]))
            cam = cc.get("campos", {})
            anotar(c, "camara", "estado", "OK", cc.get("estado"))
            anotar(c, "camara", "razon_social", _norm(v["nombre"]), _norm((cam.get("razon_social") or {}).get("valor")))
            anotar(c, "camara", "nit", v["nit"], (cam.get("nit") or {}).get("valor"))
            anotar(c, "camara", "dv", v["dv"], (cam.get("dv") or {}).get("valor"))
            anotar(c, "camara", "ciiu", v["ciiu"], (cam.get("ciiu_principal") or {}).get("valor"))
            anotar(c, "camara", "tamano", v["tamano_empresa"], (cam.get("tamano_empresa") or {}).get("valor"))
            anotar(c, "camara", "fecha_expedicion", v["fecha_camara"], (cam.get("fecha_expedicion") or {}).get("valor"))
            anotar(c, "camara", "vigencia", True, (cc.get("vigencia") or {}).get("vigente"))
            anotar(c, "camara", "renovacion_al_dia", True, (cc.get("ultimo_ano_renovado_vigente") or {}).get("al_dia"))
            anotar(c, "camara", "representantes_numeros", sorted(r["numero"] for r in v["representantes"]),
                   sorted(r.get("numero_identificacion") for r in cc.get("representantes", [])))
            anotar(c, "camara", "representantes_nombres", sorted(_norm(r["nombre_camara"]) for r in v["representantes"]),
                   sorted(_norm(r.get("nombre")) for r in cc.get("representantes", [])))
            anotar(c, "camara", "representantes_cargos", sorted(_norm(r["cargo_camara"]) for r in v["representantes"]),
                   sorted(_norm(r.get("cargo")) for r in cc.get("representantes", [])))
        cb = extraer_certificacion_bancaria(os.path.join(carpeta, v["archivos"]["certificacion_bancaria"]))
        b = cb.get("campos", {})

        def valb(nombre):
            return (b.get(nombre) or {}).get("valor")
        # El extractor recorta el punto final del nombre ("S.A.S." queda "S.A.S"): se compara sin él.
        anotar(c, "banco", "titular", _norm(v["titular"]).rstrip("."), _norm(valb("nombre_titular")).rstrip("."))
        anotar(c, "banco", "identificacion_titular", v["id_titular"],
               valb("numero_identificacion_titular"),
               iguales=lambda e, o: _digitos(o) in (e, e + v["dv"]))
        anotar(c, "banco", "banco", _norm(v["banco"]), _norm(valb("banco")))
        anotar(c, "banco", "tipo_cuenta", v["tipo_cuenta"], valb("tipo_cuenta"))
        anotar(c, "banco", "numero_cuenta", v["numero_cuenta"], valb("numero_cuenta"))
        anotar(c, "banco", "fecha_expedicion", v["fecha_certificacion"], valb("fecha_expedicion"))
    return {"terceros": len(terceros), "aciertos_por_campo": {k: {"casos": t, "aciertos": a} for k, (t, a) in sorted(ok.items())},
            "fallos": fallos}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--semilla", type=int, default=7)
    ap.add_argument("--cantidad", type=int, default=10)
    ap.add_argument("--salida", default="sinteticos")
    ap.add_argument("--tipo", choices=["juridica", "natural"], default=None, help="por defecto, 80 %% jurídicas")
    ap.add_argument("--degradar", choices=["escaneo", "foto"], default=None, help="además, versiones sin texto")
    ap.add_argument("--verificar", action="store_true", help="extraer los PDF con texto y comparar con la verdad")
    args = ap.parse_args(argv)
    generar(args.semilla, args.cantidad, args.salida, tipo=args.tipo, degradar=args.degradar)
    print(f"Generados {args.cantidad} terceros sintéticos en {args.salida}/ (verdad.json incluido).")
    if args.verificar:
        r = verificar(args.salida)
        for campo, d in r["aciertos_por_campo"].items():
            marca = "" if d["aciertos"] == d["casos"] else "   <-- revisar"
            print(f"  {campo:34s} {d['aciertos']:>4d}/{d['casos']:<4d}{marca}")
        print(f"Fallos: {len(r['fallos'])}")
        for f in r["fallos"][:15]:
            print("  ", f)
    return 0


if __name__ == "__main__":
    sys.exit(main())
