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


Z_BETA = 0.8416212335729143   # cuantil 0,80 de la normal estándar (potencia de 0,80)
# Campos simples por tipo de documento (Tabla 3): RUT 9, certificado de cámara 7, certificación bancaria 6
CAMPOS_POR_TIPO = {"rut": 9, "camara_comercio": 7, "certificacion_bancaria": 6}
RHOS = (0.1, 0.2, 0.3)
TAMANOS_DE_REFERENCIA = (141, 388, 500)


def _fi(x):
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))


def n_por_potencia(p0, p1, z_alfa=Z, z_beta=Z_BETA):
    """D-04′: documentos para que el límite inferior del intervalo supere p0 cuando la exactitud verdadera es p1 (prueba
    unilateral con alfa de 0,025 y potencia de 0,80, aproximación normal). Se redondea hacia arriba."""
    n = ((z_alfa * math.sqrt(p0 * (1 - p0)) + z_beta * math.sqrt(p1 * (1 - p1))) / (p1 - p0)) ** 2
    return math.ceil(n)


def potencia_con_n(p0, p1, n, z_alfa=Z):
    """Probabilidad de que el límite inferior supere p0 con n documentos si la exactitud verdadera es p1."""
    return _fi((math.sqrt(n) * (p1 - p0) - z_alfa * math.sqrt(p0 * (1 - p0))) / math.sqrt(p1 * (1 - p1)))


def n_efectivo(n_docs, m, rho):
    """Tamaño efectivo de n_docs documentos con m campos cada uno y correlación intraclase rho: n·m / [1 + (m − 1)·rho]."""
    return n_docs * m / (1 + (m - 1) * rho)


def documentos_para_n_efectivo(objetivo, m, rho):
    return math.ceil(objetivo * (1 + (m - 1) * rho) / m)


def n_connor(psi, delta, z_alfa=Z, z_beta=Z_BETA):
    """Pares (campos) para McNemar con proporción de discordantes psi y diferencia esperada delta (Connor, 1987)."""
    return math.ceil((z_alfa * math.sqrt(psi) + z_beta * math.sqrt(psi - delta ** 2)) ** 2 / delta ** 2)


def calcular():
    m = sum(CAMPOS_POR_TIPO.values()) / len(CAMPOS_POR_TIPO)
    requerido = n_por_potencia(P_SUPUESTA, P_ALTERNATIVA)
    tabla = [{"n": n, "semiamplitud_p090": round(semiamplitud_wilson(P_SUPUESTA, n), 4),
              "semiamplitud_p095": round(semiamplitud_wilson(P_ALTERNATIVA, n), 4),
              "por_tipo_si_se_reparte_en_tres": n // 3,
              "semiamplitud_por_tipo_p090": round(semiamplitud_wilson(P_SUPUESTA, max(n // 3, 1)), 4)} for n in TAMANOS]
    return {
        "p_supuesta": P_SUPUESTA, "p_alternativa": P_ALTERNATIVA, "confianza": 0.95, "unidad": "documento",
        "tabla": tabla,
        "minimo_para_semiamplitud": {f"{s:.2f}": minimo_para(P_SUPUESTA, s) for s in SEMIAMPLITUDES},
        "minimo_para_semiamplitud_p095": {f"{s:.2f}": minimo_para(P_ALTERNATIVA, s) for s in SEMIAMPLITUDES},
        # D-04′ (ronda 5): cálculos agregados después de la evaluación; no cambian la regla ni el tamaño
        "potencia": {"p0": P_SUPUESTA, "p1": P_ALTERNATIVA, "alfa_unilateral": 0.025, "potencia": 0.80,
                     "n_requerido": requerido,
                     "potencia_con": {str(n): round(potencia_con_n(P_SUPUESTA, P_ALTERNATIVA, n), 3)
                                      for n in TAMANOS_DE_REFERENCIA}},
        "micro_f1": {"campos_por_tipo": CAMPOS_POR_TIPO, "campos_promedio": round(m, 2),
                     "documentos_para_n_efectivo_requerido": {str(r): documentos_para_n_efectivo(requerido, m, r) for r in RHOS},
                     "n_efectivo_con_141": {str(r): round(n_efectivo(141, m, r), 1) for r in RHOS}},
        "connor": [{"discordantes": psi, "diferencia": d, "pares_de_campos": n_connor(psi, d),
                    "documentos_con_rho_0_1": math.ceil(n_connor(psi, d) * (1 + (m - 1) * 0.1) / m)}
                   for psi in (0.10, 0.20) for d in (0.05, 0.03)],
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
    p, mf = d["potencia"], d["micro_f1"]
    lineas += [
        "",
        "## Potencia, tamaño efectivo y McNemar (cálculos agregados después de la evaluación)",
        "",
        f"- Para que el límite inferior del intervalo supere {_c(p['p0'], 2)} cuando la exactitud verdadera es {_c(p['p1'], 2)} "
        f"(alfa unilateral de 0,025 y potencia de 0,80) hacen falta {p['n_requerido']} documentos. Probabilidad de lograrlo con "
        + ", ".join(f"{n} documentos: {_c(v, 2)}" for n, v in p["potencia_con"].items()) + ".",
        f"- Micro-F1: con {_c(mf['campos_promedio'], 2)} campos simples por documento en promedio, el tamaño efectivo de 141 "
        "documentos es " + ", ".join(f"{v:.0f} con ρ = {_c(float(r), 1)}" for r, v in mf["n_efectivo_con_141"].items())
        + f"; para un tamaño efectivo de {p['n_requerido']} hacen falta "
        + ", ".join(f"{v} documentos con ρ = {_c(float(r), 1)}" for r, v in mf["documentos_para_n_efectivo_requerido"].items()) + ".",
        "- McNemar (Connor, 1987), alfa bilateral de 0,05 y potencia de 0,80: "
        + "; ".join(f"{c['pares_de_campos']} pares de campos (unos {c['documentos_con_rho_0_1']} documentos con ρ = 0,1) con "
                    f"{_c(c['discordantes'], 2)} de discordantes y una diferencia de {_c(c['diferencia'], 2)}" for c in d["connor"]) + ".",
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
