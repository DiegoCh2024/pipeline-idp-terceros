# -*- coding: utf-8 -*-
"""
Inferencia del tiempo en el nivel del gestor (análisis decidido después de la medición).

Los 39 pares de la medición de tiempos están agrupados en cuatro sesiones, una por gestor, y no son independientes: la prueba
de Wilcoxon sobre los pares describe esos pares, pero no permite generalizar a los gestores. En el nivel del gestor, la
unidad independiente es la sesión, y la prueba es la de signos sobre la mediana de cada sesión. Con k sesiones, el menor
valor p bilateral posible es 2 · 0,5^k, que se alcanza cuando todas favorecen a la misma vía: con cuatro sesiones, 0,125,
de modo que ninguna prueba exacta en ese nivel podía bajar de 0,05, fuera cual fuera el resultado.

Lee resultados/medicion_2026-11-16/sensibilidad.json y escribe inferencia_por_gestor.json y .md en la misma carpeta.

Uso:
    python scripts/evaluacion/inferencia_por_gestor.py [--sensibilidad ruta.json]
"""
import argparse
import json
import math
import os

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CARPETA = os.path.join(RAIZ, "resultados", "medicion_2026-11-16")
ALFA = 0.05


def p_signos(a_favor, sesiones):
    """Prueba de signos exacta, bilateral: probabilidad de un resultado al menos tan extremo con p = 0,5."""
    extremo = min(a_favor, sesiones - a_favor)
    cola = sum(math.comb(sesiones, i) for i in range(extremo + 1)) / 2 ** sesiones
    return min(1.0, 2 * cola)


def p_minimo(sesiones):
    """El menor p bilateral alcanzable con `sesiones` unidades independientes (todas a favor de la misma vía)."""
    return p_signos(sesiones, sesiones)


def sesiones_minimas(alfa=ALFA):
    """Cuántas sesiones (gestores) hacen falta para que la prueba entre sesiones pueda bajar de `alfa`."""
    k = 1
    while p_minimo(k) >= alfa:
        k += 1
    return k


def _nivel(sesiones, a_favor):
    return {"sesiones": sesiones, "a_favor_de_la_asistida": a_favor, "p": p_signos(a_favor, sesiones),
            "p_minimo_alcanzable": p_minimo(sesiones), "puede_alcanzar_alfa": p_minimo(sesiones) < ALFA}


def analizar(ruta_sensibilidad):
    with open(ruta_sensibilidad, encoding="utf-8") as f:
        s = json.load(f)
    g = s["prueba_de_signos_entre_sesiones"]
    salida = {"alfa": ALFA, "global": _nivel(g["sesiones"], g["a_favor_de_la_asistida"]),
              "sesiones_minimas_para_alfa": sesiones_minimas(ALFA)}
    for tipo in ("natural", "juridica"):
        t = s["por_tipo_de_persona"][tipo]["sesiones"]
        salida[tipo] = _nivel(t["sesiones"], t["a_favor_de_la_asistida"])
    return salida


def _n(x, d=3):
    return f"{x:.{d}f}".replace(".", ",")


def informe(r):
    filas = [("Todos los pares", r["global"]), ("Persona natural (E1 y E2)", r["natural"]),
             ("Persona jurídica (E3 y E4)", r["juridica"])]
    lineas = [
        "# Inferencia del tiempo en el nivel del gestor",
        "",
        "Análisis decidido después de la medición. Los pares están agrupados en cuatro sesiones, una por gestor, y no son "
        "independientes: la prueba de Wilcoxon sobre los pares los describe, pero no permite generalizar a los gestores. En "
        "ese nivel la unidad es la sesión, y la prueba es la de signos sobre la mediana de cada sesión (exacta, bilateral).",
        "",
        "| Grupo | Sesiones | A favor de la asistida | p | p mínimo alcanzable | ¿Puede bajar de 0,05? |",
        "|---|---|---|---|---|---|",
    ]
    for nombre, x in filas:
        lineas.append(f"| {nombre} | {x['sesiones']} | {x['a_favor_de_la_asistida']} | {_n(x['p'])} | "
                      f"{_n(x['p_minimo_alcanzable'])} | {'sí' if x['puede_alcanzar_alfa'] else 'no'} |")
    lineas += ["", f"Para que la prueba entre sesiones pueda dar p < 0,05 bilateral hacen falta al menos "
                   f"{r['sesiones_minimas_para_alfa']} sesiones (gestores), todas a favor de la misma vía.", ""]
    return "\n".join(lineas)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--sensibilidad", default=os.path.join(CARPETA, "sensibilidad.json"))
    a = ap.parse_args()
    r = analizar(a.sensibilidad)
    with open(os.path.join(CARPETA, "inferencia_por_gestor.json"), "w", encoding="utf-8") as f:
        json.dump(r, f, ensure_ascii=False, indent=1)
    with open(os.path.join(CARPETA, "inferencia_por_gestor.md"), "w", encoding="utf-8") as f:
        f.write(informe(r))
    print(informe(r))


if __name__ == "__main__":
    main()
