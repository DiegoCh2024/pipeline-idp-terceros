# -*- coding: utf-8 -*-
"""
Muestreo del formato de los documentos de una carpeta: cuántos son PDF con texto, PDF escaneado, PDF
mixto, imagen, protegido con clave o ilegible. Sirve para decidir con datos si el resultado principal
puede apoyarse en PDF con texto.

La herramienta SOLO imprime conteos y porcentajes. No imprime nombres de archivo, rutas ni contenido,
y no copia ni envía nada: se puede ejecutar dentro del equipo donde están los documentos.

Uso:
    python scripts/muestreo_formato.py carpeta [--n 50] [--semilla 1] [--csv resumen.csv]

    --n         tamaño de la muestra aleatoria (por defecto, todos los archivos)
    --semilla   semilla del muestreo, para poder repetirlo
    --csv       guarda una fila por documento con un número secuencial y el formato; sin nombres
"""
import argparse
import csv
import math
import os
import random
import sys

IMAGENES = {".jpg", ".jpeg", ".png", ".tif", ".tiff", ".bmp", ".heic", ".webp"}
UMBRAL_CARACTERES = 20   # una página con menos caracteres de texto se considera sin capa de texto

FORMATOS = ["pdf_texto", "pdf_escaneado", "pdf_mixto", "imagen", "protegido", "ilegible", "otro"]


def clasificar(ruta):
    """Devuelve el formato del archivo sin leer su contenido más allá de contar caracteres por página."""
    extension = os.path.splitext(ruta)[1].lower()
    if extension in IMAGENES:
        return "imagen"
    if extension != ".pdf":
        return "otro"
    import pdfplumber
    try:
        with pdfplumber.open(ruta) as pdf:
            paginas = list(pdf.pages)
            if not paginas:
                return "ilegible"
            con_texto = sum(1 for p in paginas if len(p.chars) >= UMBRAL_CARACTERES)
    except Exception as error:
        nombre = type(error).__name__
        return "protegido" if "Password" in nombre or "Encrypt" in nombre else "ilegible"
    if con_texto == len(paginas):
        return "pdf_texto"
    if con_texto == 0:
        return "pdf_escaneado"
    return "pdf_mixto"


def intervalo_wilson(exitos, n, z=1.96):
    """Intervalo de confianza de Wilson (95 %) para una proporción."""
    if n == 0:
        return (0.0, 0.0)
    p = exitos / n
    denominador = 1 + z * z / n
    centro = (p + z * z / (2 * n)) / denominador
    margen = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denominador
    return (max(0.0, centro - margen), min(1.0, centro + margen))


def archivos_de(carpeta):
    for raiz, _, nombres in os.walk(carpeta):
        for nombre in nombres:
            yield os.path.join(raiz, nombre)


def resumir(formatos):
    """Conteos por formato y proporción de PDF con texto con su intervalo de confianza."""
    n = len(formatos)
    conteo = {f: formatos.count(f) for f in FORMATOS}
    texto = conteo["pdf_texto"]
    bajo, alto = intervalo_wilson(texto, n)
    return {"n": n, "conteo": conteo, "proporcion_texto": (texto / n if n else 0.0), "ic": (bajo, alto)}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("carpeta")
    ap.add_argument("--n", type=int, default=None)
    ap.add_argument("--semilla", type=int, default=1)
    ap.add_argument("--csv", default=None)
    args = ap.parse_args(argv)

    if not os.path.isdir(args.carpeta):
        print("La carpeta indicada no existe.", file=sys.stderr)
        return 2
    rutas = sorted(archivos_de(args.carpeta))
    if args.n is not None and args.n < len(rutas):
        random.Random(args.semilla).shuffle(rutas)
        rutas = rutas[:args.n]
    formatos = [clasificar(r) for r in rutas]
    r = resumir(formatos)

    print(f"Archivos analizados: {r['n']}")
    for f in FORMATOS:
        if r["conteo"][f]:
            print(f"  {f:14} {r['conteo'][f]:5}  ({100 * r['conteo'][f] / r['n']:.1f} %)")
    if r["n"]:
        print(f"PDF con texto: {100 * r['proporcion_texto']:.1f} %  "
              f"(IC 95 %: {100 * r['ic'][0]:.1f} % a {100 * r['ic'][1]:.1f} %)")
    if args.csv:
        with open(args.csv, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["numero", "formato"])
            for i, formato in enumerate(formatos, 1):
                w.writerow([i, formato])
    return 0


if __name__ == "__main__":
    sys.exit(main())
