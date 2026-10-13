# -*- coding: utf-8 -*-
"""
Lista dónde aparece cada cifra de documentos y de trámites en la ficha, el README, los documentos y el cuaderno, y qué
valor tiene, para compararlas con docs/inventario.yaml (M2 y D4 del plan de cierre de brechas). No corrige nada.

Solo imprime la frase corta que contiene la cifra (por ejemplo «5 RUT jurídicos reales»), el archivo y la línea: nunca
copia el resto de la línea, para no arrastrar identificadores.

Uso:
    python scripts/auditar_cifras.py                 # imprime el informe en Markdown
    python scripts/auditar_cifras.py --salida docs/auditoria-cifras.md
"""
import argparse
import io
import json
import os
import re
import sys
from collections import defaultdict

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ARCHIVOS_DE_TEXTO = ["ficha-definicion-proyecto-idp.md", "README.md"]
CARPETAS_DE_DOCUMENTOS = ["docs"]
CUADERNO = "Modulo2_Extraccion_RUT.ipynb"

NUMEROS_EN_LETRAS = {"dos": 2, "tres": 3, "cuatro": 4, "cinco": 5, "seis": 6, "siete": 7, "ocho": 8,
                     "nueve": 9, "diez": 10, "once": 11, "doce": 12}
CATEGORIAS = {
    "RUT": r"RUT\b(?:\s+\w+){0,2}",
    "certificado de cámara": r"(?:certificados?|c[aá]maras?)(?:\s+(?:de\s+)?(?:existencia|comercio|reales?))*",
    "certificación bancaria": r"certificaciones(?:\s+bancarias)?(?:\s+reales?)?|certificados\s+bancarios(?:\s+reales?)?",
    "documentos": r"documentos(?:\s+\w+){0,2}",
    "trámites": r"tr[aá]mites(?:\s+\w+){0,3}",
    "muestras": r"muestras(?:\s+\w+){0,2}",
    "bancos": r"bancos(?:\s+\w+){0,2}",
    "proveedores": r"proveedores(?:\s+\w+){0,2}",
}
NUMERO = r"(\d{1,3}(?:[ .]\d{3})*|\d+|" + "|".join(NUMEROS_EN_LETRAS) + r")"
PATRON = re.compile(r"(?<![\w.,/-])" + NUMERO + r"\s+(" + "|".join(f"(?:{p})" for p in CATEGORIAS.values()) + r")",
                    re.IGNORECASE)


def _valor(texto):
    texto = texto.lower()
    if texto in NUMEROS_EN_LETRAS:
        return NUMEROS_EN_LETRAS[texto]
    try:
        return int(re.sub(r"[ .]", "", texto))
    except ValueError:
        return None


def _categoria(frase):
    for nombre, patron in CATEGORIAS.items():
        if re.match(patron, frase, re.IGNORECASE):
            return nombre
    return "otra"


def _frase_corta(m):
    palabras = f"{m.group(1)} {m.group(2)}".split()
    return " ".join(palabras[:7])


def _lineas_de_texto(ruta):
    with io.open(ruta, encoding="utf-8") as f:
        for n, linea in enumerate(f, 1):
            yield n, linea


def _lineas_del_cuaderno(ruta):
    with io.open(ruta, encoding="utf-8") as f:
        nb = json.load(f)
    for i, celda in enumerate(nb["cells"]):
        for n, linea in enumerate("".join(celda["source"]).splitlines(), 1):
            if celda["cell_type"] == "markdown" or linea.lstrip().startswith("#"):
                yield f"celda {i}, línea {n}", linea


def recolectar(raiz=RAIZ):
    """[(archivo, ubicación, categoría, valor, frase)] de todas las cifras encontradas."""
    hallazgos = []
    fuentes = [(a, _lineas_de_texto(os.path.join(raiz, a))) for a in ARCHIVOS_DE_TEXTO
               if os.path.exists(os.path.join(raiz, a))]
    for carpeta in CARPETAS_DE_DOCUMENTOS:
        base = os.path.join(raiz, carpeta)
        for nombre in sorted(os.listdir(base)) if os.path.isdir(base) else []:
            if nombre.endswith(".md") and nombre != "auditoria-cifras.md":  # no se lee a sí mismo
                fuentes.append((f"{carpeta}/{nombre}", _lineas_de_texto(os.path.join(base, nombre))))
    if os.path.exists(os.path.join(raiz, CUADERNO)):
        fuentes.append((CUADERNO, _lineas_del_cuaderno(os.path.join(raiz, CUADERNO))))
    for archivo, lineas in fuentes:
        for ubicacion, linea in lineas:
            for m in PATRON.finditer(linea):
                valor = _valor(m.group(1))
                if valor is None:
                    continue
                hallazgos.append((archivo, str(ubicacion), _categoria(m.group(2)), valor, _frase_corta(m)))
    return hallazgos


def informe(hallazgos):
    por_categoria = defaultdict(lambda: defaultdict(list))
    for archivo, ubicacion, categoria, valor, frase in hallazgos:
        por_categoria[categoria][valor].append((archivo, ubicacion, frase))
    salida = ["# Auditoría de cifras de documentos y trámites", "",
              "Generado con `python scripts/auditar_cifras.py`. Lista cada cifra tal como aparece hoy, sin corregirla: la "
              "referencia correcta es `docs/inventario.yaml` (M2 y D4 del plan de cierre de brechas). Solo se copia la frase "
              "corta que contiene la cifra.", "",
              "## Resumen por categoría", "",
              "| Categoría | Valores distintos | Apariciones | ¿Revisar? |", "|---|---|---|---|"]
    for categoria in sorted(por_categoria):
        valores = sorted(por_categoria[categoria])
        total = sum(len(v) for v in por_categoria[categoria].values())
        salida.append(f"| {categoria} | {', '.join(str(v) for v in valores)} | {total} | "
                      f"{'sí' if len(valores) > 1 else 'no'} |")
    salida += ["", "Una categoría con varios valores no es necesariamente un error: la ficha es una bitácora y cada cifra era "
               "cierta el día que se escribió. Lo que cuenta es que el informe y el README usen el valor del inventario.", "",
               "## Detalle", ""]
    for categoria in sorted(por_categoria):
        salida += [f"### {categoria}", "", "| Valor | Archivo | Ubicación | Frase |", "|---|---|---|---|"]
        for valor in sorted(por_categoria[categoria]):
            for archivo, ubicacion, frase in por_categoria[categoria][valor]:
                salida.append(f"| {valor} | `{archivo}` | {ubicacion} | {frase.replace('|', '/')} |")
        salida.append("")
    return "\n".join(salida)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--salida", help="archivo Markdown donde escribir el informe (por defecto, la pantalla)")
    args = parser.parse_args(argv)
    texto = informe(recolectar())
    if args.salida:
        io.open(args.salida, "w", encoding="utf-8", newline="\n").write(texto + "\n")
        print(f"Informe escrito en {args.salida}")
    else:
        sys.stdout.reconfigure(encoding="utf-8")
        print(texto)
    return 0


if __name__ == "__main__":
    sys.exit(main())
