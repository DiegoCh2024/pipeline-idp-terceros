# -*- coding: utf-8 -*-
"""
Clasificación y extracción con el kit de la medición, con denominadores e intervalos de Wilson (revisión de la asesora, R10 y R11;
comentarios 88 y 91).

Sin errores observados, los intervalos bootstrap salen degenerados (1,000 a 1,000) y no informan precisión. Este informe:
  - R10: la matriz de confusión de la clasificación (filas: clase real; columnas: clase asignada, con «otro») y el intervalo de
    Wilson del 95 % de la proporción de documentos bien clasificados;
  - R11: la extracción en tres grupos, cada uno con su denominador y su intervalo de Wilson: campos simples (aciertos sobre
    aciertos más falsos negativos, de las tablas por campo), personas de las listas de representantes y socios, y códigos de la
    casilla 53 (aciertos sobre esperados).
Los intervalos se refieren a los documentos del generador del kit: no demuestran certeza ni generalización.

Lee los informes que ya produjo la evaluación (oe4_clasificacion.json y oe4_extraccion.md); no vuelve a correr el prototipo.

Uso:
    python scripts/evaluacion/intervalos_kit.py [--salida resultados/medicion_2026-11-16/intervalos_kit]   (escribe .md y .json)
"""
import argparse
import importlib.util
import io
import json
import os
import re
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
MEDICION = os.path.join(RAIZ, "resultados", "medicion_2026-11-16")
_spec = importlib.util.spec_from_file_location("ric_y_wilson_ik", os.path.join(AQUI, "ric_y_wilson.py"))
_ryw = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_ryw)


def wilson(aciertos, n, z=_ryw.Z_975):
    """Intervalo de Wilson del 95 %; en los extremos (x = 0 o x = n) usa la forma cerrada para no arrastrar redondeo."""
    if n > 0 and aciertos == n:
        return n / (n + z * z), 1.0
    if n > 0 and aciertos == 0:
        return 0.0, z * z / (n + z * z)
    return _ryw.wilson(aciertos, n, z)


NOMBRES = {"rut": "RUT", "camara_comercio": "Certificado de cámara", "certificacion_bancaria": "Certificación bancaria",
           "otro": "Otro"}


def bien_clasificados(matriz):
    """(documentos en la diagonal, total) de una matriz {real: {asignada: n}}."""
    total = sum(sum(f.values()) for f in matriz.values())
    return sum(f.get(real, 0) for real, f in matriz.items()), total


def _filas_de_tabla(lineas):
    for linea in lineas:
        if linea.startswith("|") and not linea.startswith("|---"):
            yield [c.strip() for c in linea.strip().strip("|").split("|")]


def grupos_de_extraccion(md):
    """Aciertos y evaluados de los campos simples (tablas por campo), de las personas y de los códigos (tabla de listas)."""
    secciones = re.split(r"^## ", md, flags=re.M)
    por_campo = next(s for s in secciones if s.startswith("Por campo"))
    listas = next(s for s in secciones if s.startswith("Campos de lista"))
    simples = [0, 0]
    for f in _filas_de_tabla(por_campo.splitlines()):
        if f[0] == "Campo":
            continue
        aciertos, fn = int(f[1]), int(f[3])
        simples[0] += aciertos
        simples[1] += aciertos + fn
    personas, codigos = [0, 0], [0, 0]
    for f in _filas_de_tabla(listas.splitlines()):
        if f[0] == "Lista":
            continue
        destino = codigos if f[0].startswith("Casilla 53") else personas
        destino[0] += int(f[6])
        destino[1] += int(f[4])
    return {"campos_simples": {"aciertos": simples[0], "evaluados": simples[1]},
            "personas": {"aciertos": personas[0], "evaluados": personas[1]},
            "codigos_casilla_53": {"aciertos": codigos[0], "evaluados": codigos[1]}}


def calcular():
    with io.open(os.path.join(MEDICION, "oe4_clasificacion.json"), encoding="utf-8") as f:
        clas = json.load(f)
    with io.open(os.path.join(MEDICION, "oe4_extraccion.md"), encoding="utf-8") as f:
        ext = f.read()
    x, n = bien_clasificados(clas["matriz"])
    salida = {"clasificacion": {"matriz": clas["matriz"], "bien_clasificados": x, "documentos": n,
                                "wilson_95": list(wilson(x, n))},
              "extraccion": {}}
    for grupo, v in grupos_de_extraccion(ext).items():
        salida["extraccion"][grupo] = dict(v, wilson_95=list(wilson(v["aciertos"], v["evaluados"])))
    return salida


def _p(x):
    return f"{x:.3f}".replace(".", ",")


def informe_md(r):
    c = r["clasificacion"]
    clases = list(c["matriz"])
    t = ["# Clasificación y extracción con el kit: denominadores e intervalos de Wilson", "",
         "Kit de la medición (180 documentos sintéticos, versión 1 del prototipo). Sin errores, los intervalos bootstrap son "
         "degenerados (1,000 a 1,000) y no informan precisión; el intervalo de Wilson del 95 % se refiere a los documentos del "
         "generador y no demuestra certeza ni generalización.", "",
         "## Clasificación del tipo de documento", "",
         "| Real \\ Asignada | " + " | ".join(NOMBRES.get(k, k) for k in clases) + " |",
         "|---|" + "---|" * len(clases)]
    for real in clases:
        t.append(f"| {NOMBRES.get(real, real)} | " + " | ".join(str(c["matriz"][real].get(a, 0)) for a in clases) + " |")
    w = c["wilson_95"]
    t += ["", f"Bien clasificados: {c['bien_clasificados']} de {c['documentos']} (IC 95 % de Wilson: {_p(w[0])} a {_p(w[1])}). "
          "La clase «otro» no tiene documentos en el kit.", "",
          "## Extracción por grupo", "",
          "| Grupo | Aciertos | Evaluados | Proporción | IC 95 % de Wilson |", "|---|---|---|---|---|"]
    nombres = {"campos_simples": "Campos simples", "personas": "Personas de representantes y socios",
               "codigos_casilla_53": "Códigos de la casilla 53"}
    for g, v in r["extraccion"].items():
        w = v["wilson_95"]
        t.append(f"| {nombres[g]} | {v['aciertos']} | {v['evaluados']} | {_p(v['aciertos'] / v['evaluados'])} | "
                 f"{_p(w[0])} a {_p(w[1])} |")
    t += ["", "Campos simples: aciertos sobre aciertos más falsos negativos, de las tablas por campo de oe4_extraccion.md. "
          "Personas y códigos: aciertos sobre los elementos esperados de la verdad de referencia.", ""]
    return "\n".join(t)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--salida", default=os.path.join(MEDICION, "intervalos_kit"))
    args = ap.parse_args(argv)
    r = calcular()
    io.open(args.salida + ".json", "w", encoding="utf-8", newline="\n").write(json.dumps(r, ensure_ascii=False, indent=2))
    io.open(args.salida + ".md", "w", encoding="utf-8", newline="\n").write(informe_md(r))
    print(informe_md(r))
    return 0


if __name__ == "__main__":
    sys.exit(main())
