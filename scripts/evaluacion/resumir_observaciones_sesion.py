# -*- coding: utf-8 -*-
"""
Resumen de la marca «¿Incompleto?» y de las observaciones de la hoja de apuntes de la medición de tiempos.

Antes de detener el cronómetro, el observador comprobaba que el formulario coincidiera con los documentos y anotaba «sí» en
«¿Incompleto?» si faltaba algo (instrucción 8 de la hoja). Este resumen cuenta esa marca por vía y copia las observaciones, que
la hoja escribe sin nombres, cargos ni horas; el código de sesión no identifica a nadie. Sirve para interpretar las omisiones de
la vía manual (exactitud_digitacion.md). La hoja no se versiona: solo este resumen.

Uso:
    python scripts/evaluacion/resumir_observaciones_sesion.py APUNTES.xlsx
        [--salida resultados/medicion_2026-11-16/observaciones_sesion]   (escribe .md y .json)
"""
import argparse
import io
import json
import os
import re
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
COL_VIA, COL_INCOMPLETO, COL_OBSERVACIONES = "Vía", "¿Incompleto? (sí/no)", "Observaciones"


def _marca(valor):
    v = str(valor or "").strip().lower()
    if v in ("si", "sí"):
        return "sí"
    return "no" if v == "no" else "sin marca"


def resumir(ruta):
    from openpyxl import load_workbook
    wb = load_workbook(ruta, read_only=True, data_only=True)
    r = {via: {"tramites": 0, "incompleto": {"no": 0, "sí": 0, "sin marca": 0}, "con_observaciones": 0}
         for via in ("manual", "asistida")}
    observaciones = []
    for s in [n for n in wb.sheetnames if re.fullmatch(r"S\d{2}", n)]:
        filas = list(wb[s].iter_rows(values_only=True))
        encabezado = list(filas[3])
        i_via, i_inc, i_obs = (encabezado.index(c) for c in (COL_VIA, COL_INCOMPLETO, COL_OBSERVACIONES))
        for f in filas[4:]:
            if not f or str(f[i_via] or "").upper() not in ("MANUAL", "ASISTIDA"):
                continue
            via = str(f[i_via]).lower()
            r[via]["tramites"] += 1
            r[via]["incompleto"][_marca(f[i_inc])] += 1
            if str(f[i_obs] or "").strip():
                r[via]["con_observaciones"] += 1
                observaciones.append({"sesion": s, "tramite": f[0], "via": via, "texto": str(f[i_obs]).strip()})
    r["observaciones"] = observaciones
    return r


def informe_md(r):
    t = ["# Marca «¿Incompleto?» y observaciones de la sesión de medición", "",
         "Resumen de la hoja de apuntes de la medición del 16 de noviembre de 2026 (huella en `LEEME.md`), que no se versiona. "
         "El observador marcaba «sí» si, antes de detener el cronómetro, el formulario no coincidía con los documentos.", "",
         "| Vía | Trámites | Marcados «no» | Marcados «sí» | Sin marca | Con observaciones |", "|---|---|---|---|---|---|"]
    for via in ("manual", "asistida"):
        x = r[via]
        t.append(f"| {via} | {x['tramites']} | {x['incompleto']['no']} | {x['incompleto']['sí']} | {x['incompleto']['sin marca']} "
                 f"| {x['con_observaciones']} |")
    t += ["", "## Observaciones, tal como se anotaron", "", "| Sesión | Trámite | Vía | Observación |", "|---|---|---|---|"]
    for o in r["observaciones"]:
        t.append(f"| {o['sesion']} | {o['tramite']} | {o['via']} | {o['texto'].replace('|', '/')} |")
    t += ["", "Las observaciones no traen nombres, cargos ni horas; el código de sesión no identifica a nadie."]
    return "\n".join(t) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("apuntes")
    ap.add_argument("--salida", default=os.path.join(RAIZ, "resultados", "medicion_2026-11-16", "observaciones_sesion"))
    a = ap.parse_args(argv)
    r = resumir(a.apuntes)
    io.open(a.salida + ".md", "w", encoding="utf-8", newline="\n").write(informe_md(r))
    io.open(a.salida + ".json", "w", encoding="utf-8", newline="\n").write(json.dumps(r, ensure_ascii=False, indent=1))
    print(f"Escrito {a.salida}.md y .json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
