# -*- coding: utf-8 -*-
"""
Muestra la ESTRUCTURA del texto de un PDF sin mostrar sus datos, para poder depurar un extractor con un documento real
sin compartir información de nadie.

Lee el texto de cada página exactamente como lo reciben los extractores (`extract_text()` de pdfplumber) y lo enmascara:
  - cada dígito pasa a 9 (se conserva la cantidad y la separación de los dígitos);
  - cada letra pasa a X (mayúscula) o x (minúscula), con los signos de puntuación intactos;
  - se conservan solo los números de casilla («98.»), el número de hoja («Hoja 3»), las palabras de un vocabulario de
    etiquetas del formulario y algunas palabras de enlace («de», «del», «y»).
Un nombre, una razón social, una dirección, un correo o un número no aparecen: salen como `XXXX XXXXXXX` o `999999`.

Al final lista las palabras que se conservaron para que usted las revise ANTES de compartir el resultado. Si alguna es un
dato personal (una palabra del vocabulario que en ese documento sea un apellido, por ejemplo), no lo comparta.

Opciones:
  --paginas 1,4          solo esas páginas (por defecto, todas)
  --conservar a,b,c      palabras de etiqueta adicionales que NO son datos (si el formulario trae etiquetas que el
                         vocabulario no conoce y salen enmascaradas)
  --etiquetas-por-forma  conserva también las líneas que empiezan con un número de casilla y solo tienen palabras en
                         minúsculas o con inicial mayúscula, sin dígitos, sin «@» y sin palabras todas en mayúscula.
                         Es más legible, pero menos estricto: revise la lista final.
  --salida archivo.txt   guarda el resultado en vez de imprimirlo

Uso:
    python scripts/estructura_sin_datos.py rut.pdf --paginas 4
    python scripts/estructura_sin_datos.py rut.pdf --paginas 4 --etiquetas-por-forma --salida estructura_hoja4.txt
"""
import argparse
import os
import re
import sys
import unicodedata

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(AQUI), "src"))

# Vocabulario de etiquetas del formulario del RUT y de los certificados (texto fijo, no datos).
VOCABULARIO_BASE = """
formulario registro unico tributario hoja principal identificacion ubicacion clasificacion concepto numero formulario
nit dv direccion seccional tipo contribuyente persona juridica natural sucesion iliquida documento cedula ciudadania
extranjeria pasaporte registro civil nacimiento tarjeta identidad razon social primer segundo apellido nombre otros nombres
pais departamento ciudad municipio principal correo electronico telefono codigo actividad economica fecha inicio ocupacion
responsabilidades calidades atributos usuarios aduaneros exportadores vigencia desde hasta composicion capital nacional
publico privado extranjero estado actual cambio matriz controlante representacion representante legal principal suplente
socios miembros juntas directivas consorcios uniones temporales valor participacion nacionalidad ingreso retiro revisor
fiscal contador generacion pdf impuestos aduanas camara comercio certificado existencia representacion legal expedicion
codigo verificacion matricula renovacion termino duracion domicilio ultimo ano renovado ingresos ordinaria tamano empresa
autorizado suscrito pagado reformas estatutos cargo identificacion banco cuenta ahorros corriente titular certifica
informa constancia expide solicitud interesado certificacion bancaria producto estado activa apertura
tipo uso exclusivo dian entidad gran direccion cual si no aplica fecha hora pagina de
""".split()
PALABRAS_DE_ENLACE = {"de", "del", "la", "las", "los", "el", "y", "e", "en", "a", "o", "u", "por", "para", "con", "sin", "al",
                      "que", "se", "su", "sus", "un", "una", "es", "como"}


def _base(token):
    t = unicodedata.normalize("NFKD", token)
    t = "".join(c for c in t if not unicodedata.combining(c))
    return re.sub(r"[^A-Za-z]", "", t).lower()


def vocabulario(extra=()):
    palabras = set(VOCABULARIO_BASE) | {_base(x) for x in extra}
    try:  # las descripciones de los catálogos del proyecto son texto público del formulario
        from idp_terceros import rut
        for catalogo in (rut.CATALOGO_RESPONSABILIDADES, rut.CATALOGO_TIPO_DOCUMENTO, rut.CATALOGO_ESTADO_ACTUAL):
            for descripcion in catalogo.values():
                palabras |= {_base(w) for w in re.split(r"\s+", str(descripcion)) if _base(w)}
    except Exception:
        pass
    palabras.discard("")
    return palabras


def _enmascarar_token(token):
    salida = []
    for c in token:
        if c.isdigit():
            salida.append("9")
        elif c.isalpha():
            salida.append("X" if c.isupper() else "x")
        else:
            salida.append(c)
    return "".join(salida)


def _es_casilla(token):
    return bool(re.fullmatch(r"\d{1,3}\.", token))


def _linea_de_etiqueta_por_forma(linea):
    """Empieza con casilla y solo tiene palabras minúsculas o con inicial mayúscula, sin dígitos ni '@'."""
    tokens = linea.split()
    if not tokens or not _es_casilla(tokens[0]):
        return False
    for t in tokens:
        if _es_casilla(t):
            continue
        if "@" in t or any(c.isdigit() for c in t):
            return False
        letras = [c for c in t if c.isalpha()]
        if len(letras) >= 2 and all(c.isupper() for c in letras):
            return False
    return True


def enmascarar_linea(linea, palabras, por_forma=False, conservadas=None):
    if por_forma and _linea_de_etiqueta_por_forma(linea):
        if conservadas is not None:
            conservadas.update(_base(t) for t in linea.split() if _base(t))
        return " ".join(linea.split())
    salida, anterior = [], ""
    for token in linea.split():
        if _es_casilla(token):
            salida.append(token)
        elif token.isdigit() and anterior == "hoja":
            salida.append(token)
        else:
            # Un token sin dígitos ni «@» se conserva si cada una de sus palabras es del vocabulario: así se leen
            # «(NIT)», «Ciudad/Municipio» o «Cédula,» sin dejar pasar nada que no sea una etiqueta.
            partes = re.findall(r"[^\W\d_]+", token)
            conocido = (partes and not any(c.isdigit() or c == "@" for c in token)
                        and all(_base(p) in palabras or _base(p) in PALABRAS_DE_ENLACE for p in partes))
            if conocido:
                salida.append(token)
                if conservadas is not None:
                    conservadas.update(_base(p) for p in partes)
            else:
                salida.append(_enmascarar_token(token))
        anterior = _base(token)
    return " ".join(salida)


def estructura(ruta_pdf, paginas=None, extra=(), por_forma=False):
    """Devuelve (texto enmascarado, palabras conservadas ordenadas)."""
    import pdfplumber
    palabras = vocabulario(extra)
    conservadas = set()
    partes = []
    with pdfplumber.open(ruta_pdf) as pdf:
        total = len(pdf.pages)
        partes.append(f"[Estructura sin datos: {total} página(s); dígitos→9, letras→X/x; solo se conservan etiquetas]")
        for n, pagina in enumerate(pdf.pages, 1):
            if paginas and n not in paginas:
                continue
            texto = pagina.extract_text() or ""
            partes.append(f"\n=== Página {n} de {total} ===")
            if not texto.strip():
                partes.append(f"(sin capa de texto; imágenes: {len(pagina.images)}: probablemente un escaneo o una fotografía)")
                continue
            for linea in texto.split("\n"):
                if linea.strip():
                    partes.append(enmascarar_linea(linea, palabras, por_forma, conservadas))
    return "\n".join(partes), sorted(c for c in conservadas if c)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pdf")
    ap.add_argument("--paginas", default=None, help="por ejemplo 1,4")
    ap.add_argument("--conservar", default="", help="palabras de etiqueta adicionales, separadas por comas")
    ap.add_argument("--etiquetas-por-forma", action="store_true")
    ap.add_argument("--salida", default=None)
    args = ap.parse_args(argv)
    if not os.path.isfile(args.pdf):
        print("ERROR: no se encontró el PDF.")
        return 3
    paginas = {int(x) for x in args.paginas.split(",")} if args.paginas else None
    extra = [x for x in args.conservar.split(",") if x.strip()]
    texto, conservadas = estructura(args.pdf, paginas, extra, args.etiquetas_por_forma)
    texto += ("\n\n[Palabras conservadas, para revisar antes de compartir; si alguna es un dato personal, NO comparta "
              "este resultado]\n" + ", ".join(conservadas))
    if args.salida:
        with open(args.salida, "w", encoding="utf-8") as f:
            f.write(texto + "\n")
        print(f"Estructura guardada en {args.salida} ({len(conservadas)} palabras conservadas).")
    else:
        print(texto)
    return 0


if __name__ == "__main__":
    sys.exit(main())
