# -*- coding: utf-8 -*-
"""
Verifica que un archivo anonimizado ya no contiene los identificadores REALES que se sustituyeron.

Se le entrega una lista de los identificadores originales (NIT, cédulas, nombres, correos, teléfonos, número de cuenta)
que se guarda FUERA del repositorio, y una o varias rutas (archivo o carpeta). El script busca cada identificador en:
  - el nombre del archivo y de las carpetas;
  - el texto de cada página, tolerando puntos, espacios y guiones en los números y cualquier orden en los nombres;
  - los metadatos, las anotaciones y los archivos adjuntos del PDF (y el XML de los .docx/.xlsx);
  - con --ocr, el texto que se lee de las imágenes (escaneos y fotografías).
Nunca imprime los identificadores: solo dice el número de orden del identificador, su tipo y dónde apareció.

Códigos de salida: 0 = sin hallazgos y todo verificable; 1 = hay hallazgos (no usar el archivo); 2 = sin hallazgos, pero
hay partes que no se pudieron verificar (imágenes sin --ocr); 3 = error de uso.

Formato de la lista (un identificador por línea; las líneas vacías y las que empiezan con # se ignoran):
    900.150.015-8
    52.123.456
    ALBERTO CARLOS ACOSTA BERMUDEZ
    contacto@empresa-real.com
    3001234567
También se acepta una etiqueta antes de dos puntos (`nit: 900.150.015-8`); la etiqueta no se usa para buscar.

Uso:
    python scripts/verificar_anonimizacion.py --identificadores ../privado/originales.txt documentos_anonimizados/
    python scripts/verificar_anonimizacion.py --identificadores ../privado/originales.txt rut_anonimizado.pdf --ocr
"""
import argparse
import os
import re
import subprocess
import sys
import unicodedata
import zipfile

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
sys.path.insert(0, os.path.join(RAIZ, "src"))

try:
    from idp_terceros.rut import calcular_dv_nit
except Exception:  # pragma: no cover - el script también debe poder usarse suelto
    calcular_dv_nit = None

EXTENSIONES_IMAGEN = {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp", ".webp"}
EXTENSIONES_TEXTO = {".txt", ".csv", ".json", ".md", ".xml", ".html"}
EXTENSIONES_OFFICE = {".docx", ".xlsx", ".pptx"}
PALABRAS_VACIAS = {"DEL", "LAS", "LOS", "SAS", "LTDA", "SA", "CIA", "Y", "DE", "LA", "EL", "EN"}
DOMINIOS_RESERVADOS = (".test", ".example", ".invalid", ".localhost", "ejemplo.com", "example.com")


# =====================================================================
# Normalización
# =====================================================================
def _sin_tildes(texto):
    texto = unicodedata.normalize("NFKD", texto or "")
    return "".join(c for c in texto if not unicodedata.combining(c))


def normalizar(texto):
    return " ".join(_sin_tildes(texto).upper().split())


def _solo_digitos(texto):
    return "".join(c for c in texto if c.isdigit())


def _patron_numero(digitos):
    """Los dígitos con, entre cada par, hasta tres caracteres que no sean letras ni dígitos (puntos, espacios, guion,
    salto de línea)."""
    return re.compile(r"[^A-Za-z0-9]{0,3}".join(re.escape(d) for d in digitos))


# =====================================================================
# Lista de identificadores
# =====================================================================
def cargar_identificadores(ruta):
    """Devuelve una lista de {indice, tipo, patrones, tokens}. El valor original solo vive en memoria."""
    identificadores, vistos = [], set()
    with open(ruta, encoding="utf-8-sig") as f:
        lineas = [l.strip() for l in f]
    indice = 0
    for linea in lineas:
        if not linea or linea.startswith("#"):
            continue
        m = re.match(r"^([A-Za-zÁÉÍÓÚÑáéíóúñ _/]{1,20}):\s*(\S.*)$", linea)
        valor = m.group(2).strip() if m and "@" not in m.group(1) else linea
        indice += 1
        entrada = {"indice": indice, "tipo": None, "numeros": [], "texto": None, "tokens": [], "correo": None}
        if "@" in valor:
            entrada["tipo"], entrada["correo"] = "correo", valor.casefold()
        else:
            digitos = _solo_digitos(valor)
            resto = re.sub(r"[\d\s.,\-/]", "", valor)
            if digitos and not resto:
                entrada["tipo"] = "numero"
                if len(digitos) >= 6:
                    entrada["numeros"].append(digitos)
                    # un NIT se imprime a veces sin el dígito de verificación
                    if calcular_dv_nit and len(digitos) >= 8 and str(calcular_dv_nit(digitos[:-1])) == digitos[-1]:
                        entrada["numeros"].append(digitos[:-1])
                else:
                    entrada["tipo"] = "numero_corto"  # menos de 6 dígitos: demasiado ambiguo para buscar
            else:
                entrada["tipo"] = "texto"
                entrada["texto"] = normalizar(valor)
                entrada["tokens"] = [t for t in re.findall(r"[A-ZÑ]{3,}", entrada["texto"]) if t not in PALABRAS_VACIAS]
        clave = (entrada["tipo"], tuple(entrada["numeros"]), entrada["texto"], entrada["correo"])
        if clave in vistos:
            continue
        vistos.add(clave)
        identificadores.append(entrada)
    return identificadores


# =====================================================================
# Búsqueda en un texto
# =====================================================================
def buscar_en_texto(texto, identificadores):
    """Devuelve [(indice, tipo, detalle)] de los identificadores hallados en `texto`."""
    hallazgos = []
    if not texto:
        return hallazgos
    norm = normalizar(texto)
    bajo = texto.casefold()
    for e in identificadores:
        if e["tipo"] == "numero":
            for d in e["numeros"]:
                if _patron_numero(d).search(texto):
                    hallazgos.append((e["indice"], "numero", "número"))
                    break
        elif e["tipo"] == "correo":
            if e["correo"] in bajo:
                hallazgos.append((e["indice"], "correo", "correo"))
        elif e["tipo"] == "texto" and e["texto"]:
            if e["texto"] in norm:
                hallazgos.append((e["indice"], "texto", "nombre completo"))
            elif len(e["tokens"]) >= 2 and all(re.search(r"\b" + re.escape(t) + r"\b", norm) for t in e["tokens"]):
                hallazgos.append((e["indice"], "texto", "palabras del nombre en otro orden"))
    return hallazgos


def _hallazgo(indice, tipo, donde, detalle=""):
    return {"indice": indice, "tipo": tipo, "donde": donde, "detalle": detalle}


# =====================================================================
# Revisión de un archivo
# =====================================================================
def _ocr_pagina(imagen):
    import pytesseract
    return pytesseract.image_to_string(imagen, lang="spa")


def _revisar_pdf(ruta, identificadores, ocr, hallazgos, avisos):
    import pdfplumber
    sin_verificar = 0
    with pdfplumber.open(ruta) as pdf:
        meta = pdf.metadata or {}
        for clave, valor in meta.items():
            if valor:
                for i, t, _ in buscar_en_texto(str(valor), identificadores):
                    hallazgos.append(_hallazgo(i, t, f"metadato '{clave}'"))
        claves_meta = sorted(k for k, v in meta.items() if v and k in ("Author", "Creator", "Title", "Subject", "Keywords", "Company"))
        if claves_meta:
            avisos.append("metadatos con valor (revisar que no identifiquen a nadie): " + ", ".join(claves_meta))
        catalogo = pdf.doc.catalog or {}
        if "Names" in catalogo or "AcroForm" in catalogo:
            avisos.append("el PDF tiene nombres/adjuntos o campos de formulario: confirmar que no contienen datos reales")
        for n, pagina in enumerate(pdf.pages, 1):
            texto = pagina.extract_text() or ""
            for i, t, d in buscar_en_texto(texto, identificadores):
                hallazgos.append(_hallazgo(i, t, f"texto, página {n}", d))
            for anot in (pagina.annots or []):
                for campo in ("contents", "title", "uri"):
                    for i, t, _ in buscar_en_texto(str(anot.get(campo) or ""), identificadores):
                        hallazgos.append(_hallazgo(i, t, f"anotación, página {n}"))
            if pagina.images or len(texto.strip()) < 20:
                if ocr:
                    try:
                        imagen = pagina.to_image(resolution=250).original
                        for i, t, d in buscar_en_texto(_ocr_pagina(imagen), identificadores):
                            hallazgos.append(_hallazgo(i, t, f"imagen (OCR), página {n}", d))
                    except Exception as e:  # tesseract no instalado, etc.
                        sin_verificar += 1
                        avisos.append(f"página {n}: no se pudo leer la imagen con OCR ({type(e).__name__})")
                else:
                    sin_verificar += 1
                    avisos.append(f"página {n}: tiene imágenes o no tiene texto; no se pudo verificar sin --ocr")
    # texto sin comprimir (anotaciones, formularios, metadatos XMP)
    with open(ruta, "rb") as f:
        crudo = f.read().decode("latin-1")
    for i, t, _ in buscar_en_texto(crudo, identificadores):
        if not any(h["indice"] == i for h in hallazgos):
            hallazgos.append(_hallazgo(i, t, "bytes del archivo"))
    correos = [c for c in re.findall(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+", crudo) if not c.casefold().endswith(DOMINIOS_RESERVADOS)]
    if correos:
        avisos.append(f"{len(correos)} dirección(es) de correo que no son de un dominio reservado: confirmar que son sintéticas")
    return sin_verificar


def _revisar_imagen(ruta, identificadores, ocr, hallazgos, avisos):
    if not ocr:
        avisos.append("es una imagen: no se pudo verificar sin --ocr")
        return 1
    try:
        from PIL import Image
        for i, t, d in buscar_en_texto(_ocr_pagina(Image.open(ruta)), identificadores):
            hallazgos.append(_hallazgo(i, t, "imagen (OCR)", d))
        return 0
    except Exception as e:
        avisos.append(f"no se pudo leer la imagen con OCR ({type(e).__name__})")
        return 1


def _revisar_office(ruta, identificadores, hallazgos, avisos):
    with zipfile.ZipFile(ruta) as z:
        for nombre in z.namelist():
            if nombre.endswith((".xml", ".rels")):
                xml = z.read(nombre).decode("utf-8", errors="ignore")
                texto = re.sub(r"<[^>]+>", " ", xml)
                for i, t, _ in buscar_en_texto(texto, identificadores):
                    hallazgos.append(_hallazgo(i, t, f"parte interna '{os.path.basename(nombre)}'"))
            elif nombre.startswith(("word/media/", "xl/media/", "ppt/media/")):
                avisos.append("el documento tiene imágenes incrustadas: no se pudieron verificar")
    return 0


def revisar_archivo(ruta, identificadores, ocr=False):
    """Devuelve {'hallazgos': [...], 'avisos': [...], 'sin_verificar': n}."""
    hallazgos, avisos = [], []
    sin_verificar = 0
    base, ext = os.path.basename(ruta), os.path.splitext(ruta)[1].lower()
    # El nombre del archivo y de las carpetas también puede ser un dato real.
    partes = [p for p in re.split(r"[\\/]", os.path.abspath(ruta)) if p]
    for i, t, _ in buscar_en_texto(" ".join(partes[-4:]), identificadores):
        hallazgos.append(_hallazgo(i, t, "nombre del archivo o de sus carpetas"))
    try:
        if ext == ".pdf":
            sin_verificar += _revisar_pdf(ruta, identificadores, ocr, hallazgos, avisos)
        elif ext in EXTENSIONES_IMAGEN:
            sin_verificar += _revisar_imagen(ruta, identificadores, ocr, hallazgos, avisos)
        elif ext in EXTENSIONES_OFFICE:
            sin_verificar += _revisar_office(ruta, identificadores, hallazgos, avisos)
        elif ext in EXTENSIONES_TEXTO:
            with open(ruta, encoding="utf-8", errors="ignore") as f:
                for i, t, _ in buscar_en_texto(f.read(), identificadores):
                    hallazgos.append(_hallazgo(i, t, "texto"))
        else:
            avisos.append(f"formato '{ext or 'sin extensión'}' sin verificar")
            sin_verificar += 1
    except Exception as e:
        avisos.append(f"no se pudo abrir el archivo ({type(e).__name__}): no está verificado")
        sin_verificar += 1
    # Un mismo identificador en un mismo lugar se reporta una vez
    unicos, vistos = [], set()
    for h in hallazgos:
        clave = (h["indice"], h["donde"])
        if clave not in vistos:
            vistos.add(clave)
            unicos.append(h)
    return {"hallazgos": unicos, "avisos": avisos, "sin_verificar": sin_verificar}


def listar_archivos(rutas):
    archivos = []
    for r in rutas:
        if os.path.isdir(r):
            for raiz, _, nombres in os.walk(r):
                archivos += [os.path.join(raiz, n) for n in sorted(nombres)]
        else:
            archivos.append(r)
    return archivos


# =====================================================================
# Informe
# =====================================================================
ETIQUETAS = {"numero": "número", "correo": "correo", "texto": "nombre o texto", "numero_corto": "número corto"}


def revisar(rutas, identificadores, ocr=False, imprimir=print):
    archivos = listar_archivos(rutas)
    resultados, total_hallazgos, total_sin_verificar = [], 0, 0
    por_tipo = {}
    for e in identificadores:
        por_tipo[e["tipo"]] = por_tipo.get(e["tipo"], 0) + 1
    detalle = ", ".join(f"{n} {ETIQUETAS.get(t, t)}" for t, n in sorted(por_tipo.items()))
    imprimir(f"Verificación de anonimización: {len(archivos)} archivo(s); {len(identificadores)} identificadores cargados "
             f"({detalle}); sus valores no se imprimen.")
    cortos = sum(1 for e in identificadores if e["tipo"] == "numero_corto")
    if cortos:
        imprimir(f"AVISO: {cortos} identificador(es) numéricos de menos de 6 dígitos no se buscan: son demasiado ambiguos.")
    for n, ruta in enumerate(archivos, 1):
        r = revisar_archivo(ruta, identificadores, ocr=ocr)
        resultados.append((ruta, r))
        total_hallazgos += len(r["hallazgos"])
        total_sin_verificar += r["sin_verificar"]
        # Si el nombre del archivo es un hallazgo, no se imprime
        nombre_expuesto = any(h["donde"].startswith("nombre del archivo") for h in r["hallazgos"])
        etiqueta = f"archivo {n}/{len(archivos)} ({os.path.splitext(ruta)[1] or 'sin extensión'})" if nombre_expuesto \
            else f"archivo {n}/{len(archivos)} ({os.path.basename(ruta)})"
        estado = "HALLAZGOS" if r["hallazgos"] else ("sin verificar" if r["sin_verificar"] else "limpio")
        imprimir(f"  {etiqueta}: {estado}")
        for h in r["hallazgos"]:
            extra = f" — {h['detalle']}" if h["detalle"] else ""
            imprimir(f"      identificador n.º {h['indice']} ({ETIQUETAS.get(h['tipo'], h['tipo'])}) en {h['donde']}{extra}")
        for a in r["avisos"]:
            imprimir(f"      aviso: {a}")
    if total_hallazgos:
        imprimir(f"RESULTADO: {total_hallazgos} hallazgo(s). No use estos archivos: aún contienen datos reales.")
        codigo = 1
    elif total_sin_verificar:
        imprimir("RESULTADO: sin hallazgos, pero hay partes que no se pudieron verificar (imágenes sin --ocr o archivos ilegibles).")
        codigo = 2
    else:
        imprimir("RESULTADO: sin hallazgos. Ningún identificador original aparece en los archivos revisados.")
        codigo = 0
    return codigo, resultados


def _dentro_del_repositorio_sin_ignorar(ruta):
    ruta = os.path.abspath(ruta)
    if not ruta.startswith(os.path.abspath(RAIZ) + os.sep):
        return False
    try:
        r = subprocess.run(["git", "-C", RAIZ, "check-ignore", "-q", ruta], capture_output=True)
        return r.returncode != 0
    except Exception:
        return True


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("rutas", nargs="+", help="archivo(s) o carpeta(s) anonimizados")
    ap.add_argument("--identificadores", required=True, help="lista de los identificadores ORIGINALES (fuera del repositorio)")
    ap.add_argument("--ocr", action="store_true", help="leer también el texto de las imágenes (requiere Tesseract)")
    ap.add_argument("--permitir-dentro-del-repo", action="store_true")
    args = ap.parse_args(argv)
    if not os.path.isfile(args.identificadores):
        print("ERROR: no se encontró la lista de identificadores.")
        return 3
    if _dentro_del_repositorio_sin_ignorar(args.identificadores) and not args.permitir_dentro_del_repo:
        print("ERROR: la lista de identificadores originales está dentro del repositorio y no está ignorada por git. "
              "Guárdela fuera del repositorio (o agréguela a .gitignore) para no subir datos reales por accidente.")
        return 3
    identificadores = cargar_identificadores(args.identificadores)
    if not identificadores:
        print("ERROR: la lista de identificadores está vacía.")
        return 3
    faltan = [r for r in args.rutas if not os.path.exists(r)]
    if faltan:
        print("ERROR: no existe alguna de las rutas indicadas.")
        return 3
    codigo, _ = revisar(args.rutas, identificadores, ocr=args.ocr)
    return codigo


if __name__ == "__main__":
    sys.exit(main())
