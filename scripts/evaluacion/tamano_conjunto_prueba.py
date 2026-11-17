# -*- coding: utf-8 -*-
"""
Tamaño del conjunto de prueba: qué tan preciso queda el intervalo de confianza de la exactitud según el número de documentos.

El criterio de decisión de la extracción y de la clasificación es 0,90 (Tabla 5 de la tesis). La unidad que se remuestrea es el
documento, porque los campos de un mismo documento no son independientes; por eso, de forma conservadora, el tamaño se cuenta en
documentos y no en campos. Para cada número de documentos se calcula la semiamplitud del intervalo de Wilson del 95 % con una
exactitud supuesta de 0,90 (el criterio) y de 0,95, y el menor número de documentos con el que la semiamplitud no pasa de 0,05 y
de 0,03. Es una cuenta de diseño, previa a abrir el conjunto: no usa ningún dato.

Uso:
    python scripts/evaluacion/tamano_conjunto_prueba.py [--salida resultados/tamano_conjunto_prueba.md]
"""
import argparse
import json
import math
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
Z = 1.959963984540054          # cuantil 0,975 de la normal estándar
P_SUPUESTA = 0.90              # criterio de decisión de la Tabla 5
P_ALTERNATIVA = 0.95
TAMANOS = (30, 50, 75, 100, 150, 200, 300, 500)
SEMIAMPLITUDES = (0.05, 0.03)


def semiamplitud_wilson(p, n, z=Z):
    """Mitad del ancho del intervalo de Wilson para una proporción observada p con n observaciones."""
    return (z / (1 + z * z / n)) * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))


def minimo_para(p, objetivo, z=Z):
    """Menor n con el que la semiamplitud de Wilson no pasa de `objetivo`."""
    n = 1
    while semiamplitud_wilson(p, n, z) > objetivo:
        n += 1
    return n


def calcular():
    tabla = [{"n": n, "semiamplitud_p090": round(semiamplitud_wilson(P_SUPUESTA, n), 4),
              "semiamplitud_p095": round(semiamplitud_wilson(P_ALTERNATIVA, n), 4),
              "por_tipo_si_se_reparte_en_tres": n // 3,
              "semiamplitud_por_tipo_p090": round(semiamplitud_wilson(P_SUPUESTA, max(n // 3, 1)), 4)} for n in TAMANOS]
    return {
        "p_supuesta": P_SUPUESTA, "p_alternativa": P_ALTERNATIVA, "confianza": 0.95, "unidad": "documento",
        "tabla": tabla,
        "minimo_para_semiamplitud": {f"{s:.2f}": minimo_para(P_SUPUESTA, s) for s in SEMIAMPLITUDES},
        "minimo_para_semiamplitud_p095": {f"{s:.2f}": minimo_para(P_ALTERNATIVA, s) for s in SEMIAMPLITUDES},
    }


def _c(x, dec=3):
    return f"{x:.{dec}f}".replace(".", ",")


def informe(d):
    m, m95 = d["minimo_para_semiamplitud"], d["minimo_para_semiamplitud_p095"]
    lineas = [
        "# Tamaño del conjunto de prueba",
        "",
        "Semiamplitud del intervalo de Wilson del 95 % según el número de documentos, con una exactitud supuesta de 0,90 (el "
        "criterio de decisión de la Tabla 5) y de 0,95. El documento es la unidad, porque los campos de un mismo documento no son "
        "independientes. Cuenta de diseño: no usa ningún dato.",
        "",
        "| Documentos | Semiamplitud con 0,90 | Semiamplitud con 0,95 | Por tipo, si se reparten en tres | Semiamplitud por tipo con 0,90 |",
        "|---|---|---|---|---|",
    ]
    for f in d["tabla"]:
        lineas.append(f"| {f['n']} | {_c(f['semiamplitud_p090'])} | {_c(f['semiamplitud_p095'])} | "
                      f"{f['por_tipo_si_se_reparte_en_tres']} | {_c(f['semiamplitud_por_tipo_p090'])} |")
    lineas += [
        "",
        f"Menor número de documentos con una semiamplitud de 0,05 o menos: {m['0.05']} con 0,90 y {m95['0.05']} con 0,95.",
        f"Con una semiamplitud de 0,03 o menos: {m['0.03']} con 0,90 y {m95['0.03']} con 0,95.",
        "",
        "Contar documentos y no campos es conservador: el intervalo real, por bootstrap sobre los documentos, queda entre este y "
        "el que darían los campos como si fueran independientes.",
    ]
    return "\n".join(lineas) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--salida", default=os.path.join(RAIZ, "resultados", "tamano_conjunto_prueba.md"))
    args = ap.parse_args(argv)
    d = calcular()
    os.makedirs(os.path.dirname(os.path.abspath(args.salida)), exist_ok=True)
    with open(args.salida, "w", encoding="utf-8", newline="\n") as f:
        f.write(informe(d))
    with open(os.path.splitext(args.salida)[0] + ".json", "w", encoding="utf-8", newline="\n") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print(informe(d))
    return 0


if __name__ == "__main__":
    sys.exit(main())
