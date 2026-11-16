# -*- coding: utf-8 -*-
"""
Pasa la hoja de apuntes de la sesión (hoja_de_apuntes.py) a la hoja de captura del kit, lista para preparar_tiempos.py y
analizar_tiempos.py (M4).

Por cada trámite escribe en Tiempos_detalle:
  tiempo_total_min     el tiempo total anotado
  interrupciones_min   la interrupción anotada, con su causa
  tiempo_activo_min    vía manual: la suma de las secciones con soporte documental (información básica, representantes, fiscal y
                       pago y banco), que es el resultado principal del protocolo; vía asistida: el total menos la interrupción
  vuelta_1_min         vía asistida: el fin de la extracción
  incompleto_si_no     tal como se anotó; observaciones: lo anotado, más las alertas y los campos corregidos de la vía asistida
Las secciones de la vía manual pasan a Secciones_manual, con su soporte documental, y las respuestas del SUS a la hoja SUS.

Un tiempo que no tenga la forma minutos:segundos detiene la conversión y se informa con la sesión y el número de trámite: no se
adivina. La salida es una copia: la hoja de captura del kit no se modifica.

Con --ensayo la copia queda marcada como ensayo (por ejemplo, para probar el análisis con datos que no vienen de una sesión), y sus
resultados no se usan como medición.

Uso:
    python scripts/evaluacion/apuntes_a_captura.py KIT APUNTES.xlsx SALIDA.xlsx [--ensayo]
"""
import argparse
import os
import re
import shutil
import sys

from openpyxl import load_workbook

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import hoja_de_apuntes as ha  # noqa: E402

MM_SS = re.compile(r"^\s*(\d{1,3}):([0-5]\d)\s*$")


def minutos(valor, donde):
    """'2:35' -> 2,5833 minutos. Vacío -> None. Cualquier otra forma es un error con su ubicación."""
    if valor is None or str(valor).strip() == "":
        return None
    m = MM_SS.match(str(valor))
    if not m:
        raise ValueError(f"{donde}: el tiempo no tiene la forma minutos:segundos (por ejemplo 2:35).")
    return int(m.group(1)) + int(m.group(2)) / 60


def _entero(valor):
    try:
        return int(valor) if valor not in (None, "") else None
    except (TypeError, ValueError):
        return None


def leer_apuntes(ruta):
    """{(codigo_sesion, par, via): registro} y la lista de respuestas del SUS."""
    wb = load_workbook(ruta, data_only=True)
    registros = {}
    for codigo in [h for h in wb.sheetnames if re.fullmatch(r"S\d\d", h)]:
        for fila in wb[codigo].iter_rows(min_row=ha.PRIMERA_FILA, values_only=True):
            if not isinstance(fila[0], int):
                continue
            donde = f"Sesión {codigo}, trámite {fila[0]}"
            via = str(fila[3]).strip().lower()
            r = {"numero": fila[0], "par": fila[1], "via": via, "gemelo": fila[4],
                 "total": minutos(fila[ha.COL_TOTAL - 1], donde),
                 "interrupcion": minutos(fila[ha.COL_INTERRUPCION - 1], donde),
                 "causa": fila[ha.COL_INTERRUPCION], "incompleto": fila[ha.COL_INCOMPLETO - 1],
                 "observaciones": fila[ha.COL_INCOMPLETO]}
            if via == "manual":
                r["secciones"] = [(nombre, soporte, minutos(fila[col - 1], donde))
                                  for (nombre, soporte), col in zip(ha.SECCIONES, ha.SOLO_MANUAL)]
            else:
                r["extraccion"] = minutos(fila[ha.SOLO_ASISTIDA[0] - 1], donde)
                r["alertas"] = _entero(fila[ha.SOLO_ASISTIDA[1] - 1])
                r["corregidos"] = _entero(fila[ha.SOLO_ASISTIDA[2] - 1])
            registros[(codigo, fila[1], via)] = r
    sus = []
    if "SUS_respuestas" in wb.sheetnames:
        sus = [f for f in wb["SUS_respuestas"].iter_rows(min_row=2, values_only=True)
               if f and f[0] is not None and any(x is not None for x in f[2:12])]
    return registros, sus


def convertir(kit, apuntes, salida, ensayo=False):
    if os.path.exists(salida):
        raise FileExistsError(f"{salida} ya existe: no se sobrescribe.")
    registros, sus = leer_apuntes(apuntes)
    shutil.copy2(os.path.join(kit, "3_hoja_de_captura.xlsx"), salida)
    wb = load_workbook(salida)
    ws = wb["Tiempos_detalle"]
    enc = [c.value for c in ws[1]]
    col = {nombre: i + 1 for i, nombre in enumerate(enc)}
    secciones = wb["Secciones_manual"]
    convertidos, faltan = 0, []
    for fila in ws.iter_rows(min_row=2):
        if not fila[0].value:
            continue
        clave = (fila[col["codigo_sesion"] - 1].value, fila[col["par"] - 1].value, fila[col["via"] - 1].value)
        r = registros.get(clave)
        if r is None or r["total"] is None:
            faltan.append(f"{clave[0]} {clave[1]} {clave[2]}")
            continue
        if r["gemelo"] != fila[col["gemelo"] - 1].value:
            raise ValueError(f"Sesión {clave[0]}, trámite {r['numero']}: el gemelo de la hoja de apuntes no es el de la asignación.")
        notas = [str(r["observaciones"])] if r["observaciones"] else []
        if r["via"] == "manual":
            con_soporte = [m for _, soporte, m in r["secciones"] if soporte == "si" and m is not None]
            activo = sum(con_soporte) if con_soporte else None
            for orden, (nombre, soporte, m) in enumerate(r["secciones"], start=1):
                if m is not None:
                    secciones.append([clave[1], clave[0], fila[col["estrato"] - 1].value, r["gemelo"], "manual", orden, nombre,
                                      round(m * 60), m, soporte])
        else:
            activo = r["total"] - (r["interrupcion"] or 0)
            fila[col["vuelta_1_min"] - 1].value = r["extraccion"]
            notas.append(f"alertas: {r['alertas'] if r['alertas'] is not None else 'sin anotar'}; campos corregidos: "
                         f"{r['corregidos'] if r['corregidos'] is not None else 'sin anotar'}")
        fila[col["tiempo_total_min"] - 1].value = r["total"]
        fila[col["interrupciones_min"] - 1].value = r["interrupcion"]
        fila[col["causa_interrupcion"] - 1].value = r["causa"]
        fila[col["tiempo_activo_min"] - 1].value = activo
        fila[col["incompleto_si_no"] - 1].value = r["incompleto"] or "no"
        fila[col["observaciones"] - 1].value = "; ".join(notas) or None
        convertidos += 1
    hoja_sus = wb["SUS"]
    for f in sus:
        hoja_sus.append(list(f[:13]))
    if ensayo:
        wb["Leeme"].insert_rows(2)
        wb["Leeme"]["A2"] = ("ENSAYO: estos tiempos no vienen de una sesión cronometrada con gestores. Sirven para probar el análisis; "
                             "sus resultados no se usan como medición.")
    wb.save(salida)
    return {"tramites": convertidos, "sin_tiempo": faltan, "respuestas_sus": len(sus), "ensayo": ensayo}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("kit")
    ap.add_argument("apuntes")
    ap.add_argument("salida")
    ap.add_argument("--ensayo", action="store_true")
    args = ap.parse_args(argv)
    try:
        r = convertir(args.kit, args.apuntes, args.salida, args.ensayo)
    except (ValueError, FileExistsError) as e:
        print(e, file=sys.stderr)
        return 2
    print(f"Trámites convertidos: {r['tramites']}; sin tiempo: {len(r['sin_tiempo'])}; respuestas del SUS: {r['respuestas_sus']}"
          + (" (ENSAYO)" if r["ensayo"] else ""))
    for x in r["sin_tiempo"]:
        print("  sin tiempo:", x)
    return 0


if __name__ == "__main__":
    sys.exit(main())
