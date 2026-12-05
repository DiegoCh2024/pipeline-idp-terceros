# -*- coding: utf-8 -*-
"""
Busca datos personales en el historial de git y en el árbol de trabajo, SIN imprimir nunca el valor encontrado.

Qué busca (en las líneas que cada commit agrega):
  nit      9 o 10 dígitos, con o sin puntos y con o sin dígito de verificación;
  cedula   un número de 6 a 10 dígitos pegado a «C.C.», «CC» o «cédula»;
  cuenta   cualquier secuencia de 10 a 20 dígitos (número de cuenta, o NIT con DV pegado);
  correo   direcciones de correo que no sean de dominios reservados para pruebas;
  binario  archivos binarios que suelen contener datos personales (PDF, imágenes, Excel, Word, bases de datos).

Los identificadores de publicaciones (DOI y URN) se quitan de cada línea antes de buscar, en cualquier archivo: identifican una
obra, no a una persona.

Excepción: los Word de `informe/` (la tesis) se versionan a propósito. No se informan como binarios: se extrae su texto (cuerpo,
encabezados, pies, notas, comentarios y metadatos) y se revisa con las mismas reglas, sin los códigos de campo ni los DOI. Un Word
de `informe/` que no se puede leer se informa como «ilegible». Las imágenes PNG de `informe/figuras/` se permiten: las generan los
scripts de `informe/herramientas/` con datos agregados.

Informa SOLO commit, archivo y tipo de patrón, con el número de coincidencias. Los valores sintéticos conocidos (NIT de
pruebas, por ejemplo) se declaran en scripts/privacidad/valores_sinteticos.txt, un valor por línea y solo dígitos; una
coincidencia cuyo valor esté ahí no se informa.

Uso:
    python scripts/privacidad/escanear_historial.py                 # historial completo (git log -p --all)
    python scripts/privacidad/escanear_historial.py --arbol         # archivos versionados hoy
    python scripts/privacidad/escanear_historial.py --arbol --ruta ruta/del/repositorio

Termina con código 1 si encuentra algo fuera de la lista blanca, 0 si no.
"""
import argparse
import os
import re
import subprocess
import sys
from collections import Counter, defaultdict

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ_PROYECTO = os.path.dirname(os.path.dirname(AQUI))
LISTA_BLANCA = os.path.join(AQUI, "valores_sinteticos.txt")

# Después del número se admite un punto final de oración, pero no un punto seguido de más dígitos (otra cifra con puntos).
PATRON_NIT = re.compile(r"(?<![\d.])(\d{3}\.?\d{3}\.?\d{3,4})(?:-\d)?(?!\d|\.\d)")
PATRON_CEDULA = re.compile(r"(?:\bc\.?\s?c\.?\b|\bc[eé]dula\b)[^\d\n]{0,25}(\d[\d.]{4,12}\d)", re.IGNORECASE)
PATRON_CUENTA = re.compile(r"(?<![\d.])(\d{10,20})(?!\d|\.\d)")
PATRON_CORREO = re.compile(r"[\w.+-]+@([\w-]+(?:\.[\w-]+)+)")
# Un identificador de publicación (DOI o URN, en un enlace o suelto) identifica una obra, no a una persona: se quita de la línea
# antes de buscar, en los Word del informe, en los archivos de texto y en el historial.
PATRON_PUBLICACION = re.compile(r"(?:https?://(?:dx\.)?doi\.org/|\bdoi:\s*|https?://urn\.fi/|\bURN:NBN:)\S+", re.IGNORECASE)
# Una huella SHA-1 (40) o SHA-256 (64) en hexadecimal identifica un archivo o un commit, no a una persona; sus tramos de dígitos
# parecerían números de cuenta.
PATRON_HUELLA = re.compile(r"\b(?:[0-9a-f]{64}|[0-9a-f]{40})\b", re.IGNORECASE)

DOMINIOS_DE_PRUEBA = {"ejemplo.test", "example.com", "example.org", "example.net", "anthropic.com", "prueba.com",
                      "test.com", "localhost", "b.co", "b.com", "x.com", "correo.com", "proveedor.com",
                      "empresa-real.com"}  # marcadores evidentes de las pruebas y de la documentación
SUFIJOS_DE_PRUEBA = (".test", ".example", ".invalid", ".localhost")
EXTENSIONES_BINARIAS_SENSIBLES = {".pdf", ".png", ".jpg", ".jpeg", ".tif", ".tiff", ".xlsx", ".xls", ".docx", ".doc",
                                  ".db", ".sqlite", ".zip"}
# Binarios que el proyecto versiona a propósito (plantilla de consentimiento sin datos de nadie).
BINARIOS_PERMITIDOS = {"docs/consentimiento-informado-prueba-real.docx",
                       # Ejemplos sintéticos con la leyenda de documento sintético (scripts/evaluacion/ejemplos_sinteticos.py)
                       "docs/ejemplos/ejemplo_rut.pdf", "docs/ejemplos/ejemplo_camara_de_comercio.pdf",
                       "docs/ejemplos/ejemplo_certificacion_bancaria.pdf",
                       # Matriz de observaciones de la asesora llenada por el autor: 447 celdas de texto revisadas con
                       # valores_en_linea sin hallazgos y sin correos; solo nombra al autor
                       "informe/Matriz_de_correcciones_108.xlsx",
                       # La misma matriz actualizada al borrador 115 (informe/herramientas/matriz_115.py): 447 celdas revisadas
                       # con valores_en_linea sin hallazgos
                       "informe/Matriz_de_correcciones_115.xlsx",
                       # La misma matriz actualizada al borrador 118 (informe/herramientas/matriz_118.py): 447 celdas revisadas
                       # con valores_en_linea sin hallazgos
                       "informe/Matriz_de_correcciones_118.xlsx",
                       # La misma matriz actualizada al borrador 121 (informe/herramientas/matriz_121.py): 447 celdas revisadas
                       # con valores_en_linea sin hallazgos
                       "informe/Matriz_de_correcciones_121.xlsx",
                       # La misma matriz actualizada al borrador 124 (informe/herramientas/matriz_124.py): 447 celdas revisadas
                       # con valores_en_linea sin hallazgos
                       "informe/Matriz_de_correcciones_124.xlsx",
                       # La misma matriz actualizada al borrador 126 (informe/herramientas/matriz_126.py): 447 celdas revisadas
                       # con valores_en_linea sin hallazgos
                       "informe/Matriz_de_correcciones_126.xlsx",
                       # La misma matriz actualizada al borrador 128 (informe/herramientas/matriz_128.py): 447 celdas revisadas
                       # con valores_en_linea sin hallazgos
                       "informe/Matriz_de_correcciones_128.xlsx",
                       # La misma matriz actualizada al borrador 130 (informe/herramientas/matriz_130.py): 447 celdas revisadas
                       # con valores_en_linea sin hallazgos
                       "informe/Matriz_de_correcciones_130.xlsx",
                       # La misma matriz actualizada al borrador 131 (informe/herramientas/matriz_131.py): 447 celdas revisadas
                       # con valores_en_linea sin hallazgos
                       "informe/Matriz_de_correcciones_131.xlsx",
                       # Gráfica de tiempo por trámite de la medición del 16 nov: solo los 39 pares, sin nombres ni códigos
                       "resultados/medicion_2026-11-16/oe4_tiempos.png"}
# Carpeta del informe: sus Word se revisan por dentro en lugar de rechazarse.
CARPETA_INFORME = "informe/"
PARTES_DE_TEXTO_DEL_WORD = re.compile(r"^(word/(document|footnotes|endnotes|comments|header\d*|footer\d*)\.xml|docProps/(core|app)\.xml)$")


def cargar_lista_blanca(ruta=LISTA_BLANCA):
    valores = set()
    if os.path.exists(ruta):
        with open(ruta, encoding="utf-8") as f:
            for linea in f:
                linea = linea.split("#")[0].strip()
                if linea:
                    valores.add(re.sub(r"\D", "", linea))
    return valores


def _digitos(texto):
    return re.sub(r"\D", "", texto)


def _correo_de_prueba(dominio):
    dominio = dominio.lower()
    enmascarado = re.fullmatch(r"[x9.]+", dominio) is not None  # xxxxxxx.xxx: salida de estructura_sin_datos.py
    return enmascarado or dominio in DOMINIOS_DE_PRUEBA or dominio.endswith(SUFIJOS_DE_PRUEBA)


def valores_en_linea(linea, lista_blanca):
    """Pares (tipo, valor) de lo que parece dato personal en la línea. Solo para exportar los reemplazos: el informe nunca
    imprime el valor."""
    linea = PATRON_HUELLA.sub(" ", PATRON_PUBLICACION.sub(" ", linea))
    pares = []
    for m in PATRON_CEDULA.finditer(linea):
        valor = _digitos(m.group(1))
        if valor not in lista_blanca:
            pares.append(("cedula", valor))
    for m in PATRON_CUENTA.finditer(linea):
        valor = m.group(1)
        # Un NIT de 9 dígitos con el DV pegado (10 dígitos) se acepta si el NIT está en la lista blanca.
        if valor not in lista_blanca and not (len(valor) == 10 and valor[:9] in lista_blanca):
            pares.append(("cuenta", valor))
    for m in PATRON_NIT.finditer(linea):
        valor = _digitos(m.group(1))
        if valor not in lista_blanca and valor[:9] not in lista_blanca:
            pares.append(("nit", valor))
    for m in PATRON_CORREO.finditer(linea):
        if not _correo_de_prueba(m.group(1)):
            pares.append(("correo", m.group(0)))
    return pares


def tipos_en_linea(linea, lista_blanca):
    """Tipos de dato personal que parece haber en la línea (sin devolver los valores)."""
    return sorted({tipo for tipo, _ in valores_en_linea(linea, lista_blanca)})


def es_word_del_informe(archivo):
    archivo = archivo.replace("\\", "/")
    return archivo.startswith(CARPETA_INFORME) and archivo.lower().endswith(".docx")


def lineas_de_word(contenido):
    """Texto de un .docx, una línea por párrafo, de las partes que pueden llevar datos (incluidos los metadatos).
    Lanza ValueError si el archivo no es un Word legible."""
    import html
    import io
    import zipfile
    try:
        z = zipfile.ZipFile(io.BytesIO(contenido))
    except zipfile.BadZipFile as e:
        raise ValueError("no es un archivo de Word") from e
    lineas = []
    for nombre in z.namelist():
        if PARTES_DE_TEXTO_DEL_WORD.match(nombre):
            xml = z.read(nombre).decode("utf-8", errors="replace")
            # Los códigos de campo (PAGEREF _Toc…, HYPERLINK…) no son texto visible y traen números internos.
            xml = re.sub(r"<w:instrText[^>]*>.*?</w:instrText>", "", xml, flags=re.S)
            if nombre.startswith("docProps/"):
                xml = re.sub(r"</[^>]+>", "\n", xml)   # cada metadato en su línea: no se juntan en un número largo
            else:
                xml = re.sub(r"</w:p>|<w:tab/>|<w:br/>", "\n", xml)
            texto = html.unescape(re.sub(r"<[^>]+>", "", xml))
            texto = re.sub(r"https?://(dx\.)?doi\.org/\S+", "", texto)   # un DOI identifica una publicación, no a una persona
            lineas += [l for l in texto.splitlines() if l.strip()]
    return lineas


def _ruta_binaria_sensible(archivo):
    extension = os.path.splitext(archivo)[1].lower()
    if es_word_del_informe(archivo):
        return False
    if archivo.replace("\\", "/").startswith(CARPETA_INFORME + "figuras/") and extension == ".png":
        return False   # figuras del informe, hechas con datos agregados por sus scripts en informe/herramientas/
    return extension in EXTENSIONES_BINARIAS_SENSIBLES and archivo.replace("\\", "/") not in BINARIOS_PERMITIDOS


def _revisar_word(contenido, clave, lista_blanca, hallazgos, valores=None):
    try:
        lineas = lineas_de_word(contenido)
    except ValueError:
        hallazgos[clave + ("ilegible",)] += 1
        return
    for linea in lineas:
        for tipo, valor in valores_en_linea(linea, lista_blanca):
            hallazgos[clave + (tipo,)] += 1
            if valores is not None:
                valores.add((tipo, valor))


def escanear_historial(ruta_repo, lista_blanca, valores=None):
    """Recorre TODOS los commits (git log -p --all) y devuelve {(commit, archivo, tipo): coincidencias}."""
    # --no-textconv: Git para Windows convierte los .docx a texto en el diff (astextplain), con los códigos de campo sin
    # filtrar. Los Word del informe se leen aparte, con lineas_de_word.
    comando = ["git", "-C", ruta_repo, "log", "-p", "--all", "--no-color", "--no-textconv", "-U0", "--format=@@commit %H"]
    proceso = subprocess.Popen(comando, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    hallazgos = Counter()
    commit, completo, archivo, binario = None, None, None, False
    words = []
    for bruta in proceso.stdout:
        linea = bruta.decode("utf-8", errors="replace").rstrip("\r\n")
        if linea.startswith("@@commit "):
            completo = linea.split(" ", 1)[1]
            commit, archivo = completo[:10], None
        elif linea.startswith("diff --git "):
            archivo = linea.rsplit(" b/", 1)[-1]
            if es_word_del_informe(archivo):
                words.append((completo, commit, archivo))
            # Por extensión y no por cómo git muestre el diff: un PDF puede salir como texto según la configuración.
            if _ruta_binaria_sensible(archivo):
                hallazgos[(commit, archivo, "binario")] += 1
            # Un binario se informa como tal (o pasa si su ruta está autorizada); su contenido no se lee como texto: la tabla
            # interna de un PDF trae números de 10 dígitos que parecerían cuentas. Los Word del informe se leen aparte.
            binario = os.path.splitext(archivo)[1].lower() in EXTENSIONES_BINARIAS_SENSIBLES
        elif linea.startswith("+") and not linea.startswith("+++"):
            if binario:
                continue
            for tipo, valor in valores_en_linea(linea[1:], lista_blanca):
                hallazgos[(commit, archivo or "?", tipo)] += 1
                if valores is not None:
                    valores.add((tipo, valor))
    proceso.wait()
    if proceso.returncode != 0:
        raise RuntimeError("git log falló: " + proceso.stderr.read().decode("utf-8", errors="replace"))
    # El diff de un Word no trae su texto: se lee cada versión que agregó o cambió un commit (si la borró, no hay qué leer).
    for completo, commit, archivo in words:
        r = subprocess.run(["git", "-C", ruta_repo, "show", f"{completo}:{archivo}"], capture_output=True)
        if r.returncode == 0:
            _revisar_word(r.stdout, (commit, archivo), lista_blanca, hallazgos, valores)
    return hallazgos


def escanear_arbol(ruta_repo, lista_blanca):
    """Recorre los archivos versionados hoy y devuelve {("ARBOL", archivo, tipo): coincidencias}."""
    salida = subprocess.run(["git", "-C", ruta_repo, "ls-files", "-z"], capture_output=True, check=True).stdout
    hallazgos = Counter()
    for nombre in salida.decode("utf-8", errors="replace").split("\0"):
        if not nombre:
            continue
        ruta = os.path.join(ruta_repo, nombre)
        if not os.path.isfile(ruta):
            continue
        if es_word_del_informe(nombre):
            with open(ruta, "rb") as f:
                _revisar_word(f.read(), ("ARBOL", nombre), lista_blanca, hallazgos)
            continue
        if _ruta_binaria_sensible(nombre):
            hallazgos[("ARBOL", nombre, "binario")] += 1
            continue
        try:
            with open(ruta, encoding="utf-8", errors="strict") as f:
                for linea in f:
                    for tipo in tipos_en_linea(linea, lista_blanca):
                        hallazgos[("ARBOL", nombre, tipo)] += 1
        except (UnicodeDecodeError, OSError):
            continue  # binario no sensible o ilegible: no hay texto que revisar
    return hallazgos


def informar(hallazgos, salida=None):
    """Imprime commit, archivo y tipo; nunca un valor."""
    salida = salida or sys.stdout
    if not hallazgos:
        print("Sin hallazgos: ningún dato personal fuera de la lista blanca.", file=salida)
        return
    por_commit = defaultdict(list)
    for (commit, archivo, tipo), cuantos in sorted(hallazgos.items()):
        por_commit[commit].append((archivo, tipo, cuantos))
    for commit, filas in por_commit.items():
        print(f"commit {commit}", file=salida)
        for archivo, tipo, cuantos in filas:
            print(f"    {tipo:8s} x{cuantos:<4d} {archivo}", file=salida)
    print(f"\n{len(hallazgos)} combinaciones commit/archivo/tipo en {len(por_commit)} commits o en el árbol.", file=salida)


def _formas_de_escritura(tipo, valor):
    """Formas en que un valor pudo quedar escrito en el historial."""
    if tipo in ("nit", "cedula") and len(valor) >= 7:
        punto = ".".join([valor[:-6] or "", valor[-6:-3], valor[-3:]]).lstrip(".")
        return [valor, punto, punto.replace(".", " ")]
    return [valor]


def exportar_reemplazos(valores, ruta, ruta_repo):
    """Escribe el archivo de reemplazos de git filter-repo (--replace-text): una línea «valor==>reemplazo» por forma de
    escritura. Contiene los datos reales que se van a borrar, así que se niega a escribirlo dentro del repositorio."""
    raiz = os.path.realpath(ruta_repo)
    destino = os.path.realpath(ruta)
    if destino == raiz or destino.startswith(raiz + os.sep):
        raise ValueError("El archivo de reemplazos contiene datos reales: guárdelo FUERA del repositorio.")
    lineas = []
    for tipo, valor in sorted(valores):
        for forma in _formas_de_escritura(tipo, valor):
            # Cada dígito pasa a 0 y se conservan los separadores, de modo que el reemplazo tiene la forma del original.
            reemplazo = "correo@ejemplo.test" if tipo == "correo" else re.sub(r"\d", "0", forma)
            lineas.append(f"{forma}==>{reemplazo}")
    with open(destino, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(dict.fromkeys(lineas)) + "\n")
    return len(lineas)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--arbol", action="store_true", help="revisar los archivos versionados hoy en vez del historial")
    parser.add_argument("--ruta", default=RAIZ_PROYECTO, help="raíz del repositorio (por defecto, este proyecto)")
    parser.add_argument("--lista-blanca", default=LISTA_BLANCA)
    parser.add_argument("--exportar-reemplazos", metavar="ARCHIVO",
                        help="con el historial: escribe fuera del repositorio el archivo de reemplazos de git filter-repo")
    args = parser.parse_args(argv)
    lista_blanca = cargar_lista_blanca(args.lista_blanca)
    if args.exportar_reemplazos and args.arbol:
        parser.error("--exportar-reemplazos solo aplica al historial")
    valores = set() if args.exportar_reemplazos else None
    hallazgos = (escanear_arbol(args.ruta, lista_blanca) if args.arbol
                 else escanear_historial(args.ruta, lista_blanca, valores))
    informar(hallazgos)
    if valores:
        cuantas = exportar_reemplazos(valores, args.exportar_reemplazos, args.ruta)
        print(f"Reemplazos escritos: {cuantas} líneas en el archivo indicado (fuera del repositorio).")
    return 1 if hallazgos else 0


if __name__ == "__main__":
    sys.exit(main())
