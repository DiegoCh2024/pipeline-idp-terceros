# -*- coding: utf-8 -*-
"""
Genera las tablas de conteo en Markdown a partir de docs/inventario.yaml, la fuente única de las cifras de documentos.

Valida el inventario (valores admitidos, códigos únicos, coherencia entre columnas) y falla con un mensaje claro si algo no
cuadra, en vez de contar categorías inventadas por un error de digitación.

Uso:
    python scripts/inventario_resumen.py                          # tablas en pantalla
    python scripts/inventario_resumen.py --salida resultados/inventario.md
"""
import argparse
import io
import os
import re
import sys
from collections import Counter

import yaml

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUTA_INVENTARIO = os.path.join(RAIZ, "docs", "inventario.yaml")

VALORES = {
    "tipo": {"rut", "cc", "cb"},
    "origen": {"real", "sintetico"},
    "formato": {"nativo", "escaneado"},
    "tipo_persona": {"natural", "juridica"},
    "vigencia_a_la_carga": {"vigente", "vencido"},
    "conjunto": {"desarrollo", "reservado"},
    "motivo_regla_nueva": {"si", "no"},
}
NOMBRE_TIPO = {"rut": "RUT", "cc": "Certificado de existencia y representación legal", "cb": "Certificación bancaria"}
CAMPOS = ["id", "tipo", "origen", "formato", "emisor", "tipo_persona", "vigencia_a_la_carga", "conjunto",
          "motivo_regla_nueva", "commit_regla"]


class InventarioInvalido(ValueError):
    pass


def cargar(ruta=RUTA_INVENTARIO):
    with io.open(ruta, encoding="utf-8") as f:
        return yaml.safe_load(f)


def validar(inventario):
    """Lanza InventarioInvalido con TODOS los problemas que encuentre, no solo el primero."""
    problemas = []
    documentos = inventario.get("documentos") or []
    vistos = set()
    for i, d in enumerate(documentos, 1):
        etiqueta = d.get("id") or f"fila {i}"
        for campo in CAMPOS:
            if campo not in d:
                problemas.append(f"{etiqueta}: falta el campo {campo}")
        if d.get("id") in vistos:
            problemas.append(f"{etiqueta}: código repetido")
        vistos.add(d.get("id"))
        if d.get("id") is not None and not re.fullmatch(r"D\d{3,}", str(d["id"])):
            problemas.append(f"{etiqueta}: el código debe ser D001, D002...")
        for campo, admitidos in VALORES.items():
            # YAML 1.1 lee «no» y «si» sin comillas como booleanos; se acepta y se normaliza.
            valor = d.get(campo)
            if valor in (True, False):
                valor = "si" if valor else "no"
            if campo in d and valor not in admitidos:
                problemas.append(f"{etiqueta}: {campo}={d.get(campo)!r} no es uno de {sorted(admitidos)}")
        if d.get("tipo") in ("cc", "cb") and not d.get("emisor"):
            problemas.append(f"{etiqueta}: un documento {d.get('tipo')} debe indicar el emisor (cámara o banco)")
        if d.get("tipo") == "rut" and d.get("emisor"):
            problemas.append(f"{etiqueta}: el RUT no tiene emisor")
        regla = _si_no(d.get("motivo_regla_nueva"))
        if regla == "si" and not d.get("commit_regla"):
            problemas.append(f"{etiqueta}: motivó una regla nueva pero no indica el commit")
        if regla == "no" and d.get("commit_regla"):
            problemas.append(f"{etiqueta}: indica un commit de regla pero dice que no motivó ninguna")
        if d.get("conjunto") == "reservado" and regla == "si":
            problemas.append(f"{etiqueta}: un documento reservado no puede haber motivado una regla (se habría usado para desarrollar)")
    if problemas:
        raise InventarioInvalido("Inventario con problemas:\n  - " + "\n  - ".join(problemas))
    return documentos


def _si_no(valor):
    if valor in (True, False):
        return "si" if valor else "no"
    return valor


def _tabla(titulo, encabezados, filas):
    salida = [f"### {titulo}", "", "| " + " | ".join(encabezados) + " |", "|" + "---|" * len(encabezados)]
    salida += ["| " + " | ".join(str(c) for c in fila) + " |" for fila in filas]
    return "\n".join(salida) + "\n"


def resumen(inventario):
    documentos = validar(inventario)
    total = len(documentos)
    partes = [f"## Inventario de documentos\n\nTotal: {total} documentos.\n"]

    filas = []
    for tipo, nombre in NOMBRE_TIPO.items():
        de_tipo = [d for d in documentos if d["tipo"] == tipo]
        c = Counter(d["origen"] for d in de_tipo)
        filas.append([nombre, len(de_tipo), c["real"], c["sintetico"]])
    filas.append(["Total", total, sum(1 for d in documentos if d["origen"] == "real"),
                  sum(1 for d in documentos if d["origen"] == "sintetico")])
    partes.append(_tabla("Por tipo de documento y origen", ["Documento", "Total", "Reales", "Sintéticos"], filas))

    filas = []
    for tipo, nombre in NOMBRE_TIPO.items():
        de_tipo = [d for d in documentos if d["tipo"] == tipo]
        c = Counter(d["formato"] for d in de_tipo)
        filas.append([nombre, c["nativo"], c["escaneado"]])
    partes.append(_tabla("Por tipo de documento y formato", ["Documento", "Nativo", "Escaneado"], filas))

    filas = []
    for conjunto in ("desarrollo", "reservado"):
        de_conjunto = [d for d in documentos if d["conjunto"] == conjunto]
        c = Counter(d["tipo"] for d in de_conjunto)
        filas.append([conjunto, len(de_conjunto), c["rut"], c["cc"], c["cb"]])
    partes.append(_tabla("Por conjunto", ["Conjunto", "Total", "RUT", "Certificado de cámara", "Certificación bancaria"], filas))

    desarrollo = [d for d in documentos if d["conjunto"] == "desarrollo"]
    con_regla = [d for d in desarrollo if _si_no(d["motivo_regla_nueva"]) == "si"]
    tasa = f"{100 * len(con_regla) / len(desarrollo):.1f} %" if desarrollo else "sin documentos"
    partes.append(_tabla("Documentos de desarrollo que motivaron una regla nueva (insumo de C4)",
                         ["Documentos de desarrollo", "Motivaron una regla", "Proporción"],
                         [[len(desarrollo), len(con_regla), tasa]]))

    for campo, titulo in (("tipo_persona", "Por tipo de persona"), ("vigencia_a_la_carga", "Por vigencia a la fecha de carga")):
        c = Counter(d[campo] for d in documentos)
        partes.append(_tabla(titulo, [campo.replace("_", " ").capitalize(), "Documentos"],
                             [[k, c[k]] for k in sorted(VALORES[campo])]))

    for tipo, titulo in (("cb", "Bancos emisores"), ("cc", "Cámaras de comercio emisoras")):
        c = Counter(d["emisor"] for d in documentos if d["tipo"] == tipo)
        if c:
            partes.append(_tabla(titulo, ["Emisor", "Documentos"], [[k, c[k]] for k in sorted(c)]))
    return "\n".join(partes)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--inventario", default=RUTA_INVENTARIO)
    parser.add_argument("--salida", help="archivo Markdown donde escribir las tablas (por defecto, la pantalla)")
    args = parser.parse_args(argv)
    try:
        texto = resumen(cargar(args.inventario))
    except InventarioInvalido as e:
        print(e, file=sys.stderr)
        return 1
    if args.salida:
        os.makedirs(os.path.dirname(os.path.abspath(args.salida)), exist_ok=True)
        io.open(args.salida, "w", encoding="utf-8", newline="\n").write(texto + "\n")
        print(f"Tablas escritas en {args.salida}")
    else:
        sys.stdout.reconfigure(encoding="utf-8")
        print(texto)
    return 0


if __name__ == "__main__":
    sys.exit(main())
