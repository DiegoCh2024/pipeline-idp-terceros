# -*- coding: utf-8 -*-
"""
Cota de la concordancia de lo guardado en la plataforma, en la medición del 16 de noviembre de 2026 (verificación del borrador
121, punto 2.5).

La concordancia de la vía manual (exactitud_digitacion.json) se midió con el formulario impreso del ambiente de calidad. De sus
vacíos, los revisados en pantalla (a1_persistencia.json) estaban guardados en la plataforma con el valor de la verdad, y los demás
no se revisaron (r07_origen_vacios.json). Lo guardado en la plataforma coincide entonces con el documento en al menos los correctos
del impreso más los vacíos verificados como correctos, y a lo sumo en todos los campos. Es aritmética sobre resultados registrados:
no lee datos de fuera del repositorio ni es una medición nueva.

Uso:
    python scripts/evaluacion/cota_concordancia_plataforma.py [--salida resultados/medicion_2026-11-16/cota_plataforma]
"""
import argparse
import io
import json
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
MED = os.path.join(RAIZ, "resultados", "medicion_2026-11-16")
GUARDADO = "vacío en el impreso, guardado en la plataforma"
SIN_REVISAR = "vacío en el impreso, sin revisar en pantalla"


def cota(global_exactitud, campos_a1, clases_r07):
    """`global_exactitud`: el bloque global de exactitud_digitacion; `campos_a1`: los conteos por campo de a1_persistencia;
    `clases_r07`: el origen de los vacíos de los trámites del análisis (r07_origen_vacios, clases_principal)."""
    vacios = global_exactitud["omisiones"]
    assert clases_r07.get(GUARDADO, 0) + clases_r07.get(SIN_REVISAR, 0) == vacios, "los vacíos no cuadran con las omisiones"
    verificados = campos_a1.get("vacio|correcto", 0)          # guardados en la plataforma con el valor de la verdad
    assert verificados <= clases_r07.get(GUARDADO, 0)
    inferior = global_exactitud["correctos"] + verificados
    n = global_exactitud["campos"]
    r = {"campos": n, "correctos_impreso": global_exactitud["correctos"], "vacios": vacios,
         "vacios_verificados_correctos": verificados, "sin_verificar": clases_r07.get(SIN_REVISAR, 0),
         "cota_inferior": inferior, "cota_superior": n, "proporcion_impreso": global_exactitud["correctos"] / n,
         "proporcion_inferior": inferior / n}
    if "prototipo_correctos" in global_exactitud:
        # diferencia del prototipo frente a lo guardado en la plataforma: la mayor, con la cota inferior; la menor, con la superior
        p = global_exactitud["prototipo_correctos"]
        r.update(prototipo_correctos=p, diferencia_impreso=(p - global_exactitud["correctos"]) / n,
                 diferencia_maxima=(p - inferior) / n, diferencia_minima=(p - n) / n)
    return r


def cota_desde_resultados(carpeta=MED):
    def leer(nombre):
        with io.open(os.path.join(carpeta, nombre), encoding="utf-8") as f:
            return json.load(f)
    return cota(leer("exactitud_digitacion.json")["global"], leer("a1_persistencia.json")["campos"],
                leer("r07_origen_vacios.json")["clases_principal"])


def informe_md(r):
    c = lambda x: f"{x:.3f}".replace(".", ",")  # noqa: E731
    return "\n".join([
        "# Cota de la concordancia de lo guardado en la plataforma", "",
        "Generado por scripts/evaluacion/cota_concordancia_plataforma.py a partir de exactitud_digitacion.json, "
        "a1_persistencia.json y r07_origen_vacios.json (datos sintéticos del kit; solo agregados).", "",
        "| Medida | Campos | Proporción |", "|---|---|---|",
        f"| Correctos en el formulario impreso | {r['correctos_impreso']} de {r['campos']} | {c(r['proporcion_impreso'])} |",
        f"| Vacíos del impreso revisados en pantalla: guardados con el valor de la verdad | {r['vacios_verificados_correctos']} de "
        f"{r['vacios']} | — |",
        f"| Vacíos sin revisar en pantalla | {r['sin_verificar']} de {r['vacios']} | — |",
        f"| Concordancia de lo guardado en la plataforma, cota inferior | {r['cota_inferior']} de {r['campos']} | "
        f"{c(r['proporcion_inferior'])} |",
        f"| Concordancia de lo guardado en la plataforma, cota superior | {r['cota_superior']} de {r['campos']} | 1,000 |", ""] + (
        ["| Diferencia del prototipo | Frente al impreso | Frente a lo guardado en la plataforma |", "|---|---|---|",
         f"| Prototipo ({r['prototipo_correctos']} de {r['campos']}) menos la vía manual | {c(r['diferencia_impreso'])} | de "
         f"{c(r['diferencia_minima'])} a {c(r['diferencia_maxima'])} |", ""] if "diferencia_maxima" in r else []) + [
        "La cota inferior supone que los vacíos sin revisar no están guardados; la superior, que todos lo están con el valor de la "
        "verdad. El valor exacto no se conoce, porque esos vacíos no se revisaron en pantalla.", ""])


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--salida", default=os.path.join(MED, "cota_plataforma"))
    args = ap.parse_args(argv)
    r = cota_desde_resultados()
    io.open(args.salida + ".json", "w", encoding="utf-8", newline="\n").write(json.dumps(r, ensure_ascii=False, indent=2))
    io.open(args.salida + ".md", "w", encoding="utf-8", newline="\n").write(informe_md(r))
    print(informe_md(r))
    return 0


if __name__ == "__main__":
    sys.exit(main())
