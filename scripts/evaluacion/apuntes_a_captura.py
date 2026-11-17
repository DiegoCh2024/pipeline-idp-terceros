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

Con --ajustes se aplican reglas de anotación escritas antes de analizar (por ejemplo, el total asistido anotado en la columna de la
extracción, o «0:0» como «sin interrupción»). No cambian ningún tiempo medido, se cuentan y quedan en la hoja Leeme de la salida.

Con --ensayo la copia queda marcada como ensayo (por ejemplo, para probar el análisis con datos que no vienen de una sesión), y sus
resultados no se usan como medición.

Uso:
    python scripts/evaluacion/apuntes_a_captura.py KIT APUNTES.xlsx SALIDA.xlsx [--ajustes AJUSTES.yaml] [--ensayo]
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
MM_S = re.compile(r"^\s*(\d{1,3}):(\d)\s*$")
CERO = re.compile(r"^\s*0+:0+\s*$")

# Ajustes de anotación: reglas escritas antes de analizar que dicen cómo se anotó, sin cambiar ningún tiempo medido. Cada uno se
# aplica solo si el archivo de ajustes lo pide, y se cuenta.
AJUSTES = ("total_asistida_desde_extraccion", "total_manual_suma_de_secciones", "cero_como_vacio", "segundos_de_un_digito",
           "interrupcion_despues_del_fin", "excluidos")


def minutos(valor, donde, ajustes=None, contador=None):
    """'2:35' -> 2,5833 minutos. Vacío -> None. Cualquier otra forma es un error con su ubicación.

    Con los ajustes: «0:0» es vacío (cero_como_vacio) y «0:8» son 8 segundos (segundos_de_un_digito)."""
    ajustes, contador = ajustes or {}, contador if contador is not None else {}
    if valor is None or str(valor).strip() == "":
        return None
    texto = str(valor)
    if ajustes.get("cero_como_vacio") and CERO.match(texto) and not MM_SS.match(texto):
        contador["cero_como_vacio"] = contador.get("cero_como_vacio", 0) + 1
        return None
    m = MM_SS.match(texto)
    if not m and ajustes.get("segundos_de_un_digito"):
        m = MM_S.match(texto)
        if m:
            contador["segundos_de_un_digito"] = contador.get("segundos_de_un_digito", 0) + 1
    if not m:
        raise ValueError(f"{donde}: el tiempo no tiene la forma minutos:segundos (por ejemplo 2:35).")
    return int(m.group(1)) + int(m.group(2)) / 60


def _entero(valor):
    try:
        return int(valor) if valor not in (None, "") else None
    except (TypeError, ValueError):
        return None


def leer_apuntes(ruta, ajustes=None, contador=None):
    """{(codigo_sesion, par, via): registro} y la lista de respuestas del SUS."""
    ajustes = ajustes or {}
    contador = contador if contador is not None else {}
    leer = lambda v, d: minutos(v, d, ajustes, contador)  # noqa: E731
    wb = load_workbook(ruta, data_only=True)
    registros = {}
    for codigo in [h for h in wb.sheetnames if re.fullmatch(r"S\d\d", h)]:
        for fila in wb[codigo].iter_rows(min_row=ha.PRIMERA_FILA, values_only=True):
            if not isinstance(fila[0], int):
                continue
            donde = f"Sesión {codigo}, trámite {fila[0]}"
            via = str(fila[3]).strip().lower()
            r = {"numero": fila[0], "par": fila[1], "via": via, "gemelo": fila[4],
                 "total": leer(fila[ha.COL_TOTAL - 1], donde),
                 "interrupcion": leer(fila[ha.COL_INTERRUPCION - 1], donde),
                 "causa": fila[ha.COL_INTERRUPCION], "incompleto": fila[ha.COL_INCOMPLETO - 1],
                 "observaciones": fila[ha.COL_INCOMPLETO]}
            if via == "manual":
                r["secciones"] = [(nombre, soporte, leer(fila[col - 1], donde))
                                  for (nombre, soporte), col in zip(ha.SECCIONES, ha.SOLO_MANUAL)]
            else:
                r["extraccion"] = leer(fila[ha.SOLO_ASISTIDA[0] - 1], donde)
                r["alertas"] = _entero(fila[ha.SOLO_ASISTIDA[1] - 1])
                r["corregidos"] = _entero(fila[ha.SOLO_ASISTIDA[2] - 1])
            registros[(codigo, fila[1], via)] = r
    sus = []
    if "SUS_respuestas" in wb.sheetnames:
        sus = [f for f in wb["SUS_respuestas"].iter_rows(min_row=2, values_only=True)
               if f and f[0] is not None and any(x is not None for x in f[2:12])]
    return registros, sus


def aplicar_ajustes(registros, ajustes, contador):
    """Aplica las reglas de anotación a los registros leídos. No cambia ningún tiempo medido: dice dónde quedó cada uno."""
    despues = {(str(x["sesion"]), int(x["tramite"])) for x in ajustes.get("interrupcion_despues_del_fin") or []}
    excluidos = {(str(x["sesion"]), int(x["tramite"])): x.get("motivo", "") for x in ajustes.get("excluidos") or []}
    sumar = lambda clave: contador.__setitem__(clave, contador.get(clave, 0) + 1)  # noqa: E731
    for (codigo, _par, via), r in registros.items():
        if via == "asistida" and ajustes.get("total_asistida_desde_extraccion") and r["total"] is None and r["extraccion"] is not None:
            r["total"], r["extraccion"] = r["extraccion"], None
            sumar("total_asistida_desde_extraccion")
        if via == "manual" and ajustes.get("total_manual_suma_de_secciones") and r["total"] is None:
            medidas = [m for _, _, m in r["secciones"] if m is not None]
            if medidas:
                r["total"] = sum(medidas)
                sumar("total_manual_suma_de_secciones")
        if (codigo, r["numero"]) in despues and r["interrupcion"]:
            r["nota_ajuste"] = (f"pregunta después del fin del trámite ({round(r['interrupcion'] * 60)} s), fuera del tiempo medido: "
                                "no se resta")
            r["interrupcion"] = None
            sumar("interrupcion_despues_del_fin")
    for (codigo, numero), motivo in excluidos.items():
        for (c, par, via), r in registros.items():
            if c == codigo and r["numero"] == numero:
                r["nota_ajuste"] = f"excluido: {motivo}"
                # el otro trámite del mismo par también lleva la marca, para que el par entero salga del análisis
                for (c2, par2, _v2), r2 in registros.items():
                    if c2 == codigo and par2 == par and r2 is not r:
                        r2["nota_ajuste"] = f"excluido: {motivo} (en el otro trámite del par)"
                sumar("excluidos")


def convertir(kit, apuntes, salida, ensayo=False, ajustes=None):
    if os.path.exists(salida):
        raise FileExistsError(f"{salida} ya existe: no se sobrescribe.")
    ajustes = ajustes or {}
    contador = {}
    registros, sus = leer_apuntes(apuntes, ajustes, contador)
    aplicar_ajustes(registros, ajustes, contador)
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
        if r.get("nota_ajuste"):
            notas.append(r["nota_ajuste"])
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
        if r["via"] == "asistida" and r["extraccion"] is None:
            fila[col["vuelta_1_min"] - 1].value = None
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
    aplicados = {clave: contador.get(clave, 0) for clave in AJUSTES}
    if any(aplicados.values()):
        wb["Leeme"].insert_rows(2)
        wb["Leeme"]["A2"] = ("Ajustes de anotación aplicados al convertir la hoja de apuntes (cuántas veces): "
                             + ", ".join(f"{k} {v}" for k, v in aplicados.items() if v) + ".")
    wb.save(salida)
    return {"tramites": convertidos, "sin_tiempo": faltan, "respuestas_sus": len(sus), "ensayo": ensayo,
            "ajustes_aplicados": aplicados}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("kit")
    ap.add_argument("apuntes")
    ap.add_argument("salida")
    ap.add_argument("--ensayo", action="store_true")
    ap.add_argument("--ajustes", default=None, help="YAML con las reglas de anotación de la sesión (docs/...)")
    args = ap.parse_args(argv)
    try:
        ajustes = None
        if args.ajustes:
            import yaml
            with open(args.ajustes, encoding="utf-8") as f:
                ajustes = yaml.safe_load(f) or {}
        r = convertir(args.kit, args.apuntes, args.salida, args.ensayo, ajustes)
    except (ValueError, FileExistsError) as e:
        print(e, file=sys.stderr)
        return 2
    print(f"Trámites convertidos: {r['tramites']}; sin tiempo: {len(r['sin_tiempo'])}; respuestas del SUS: {r['respuestas_sus']}"
          + (" (ENSAYO)" if r["ensayo"] else ""))
    aplicados = {k: v for k, v in r["ajustes_aplicados"].items() if v}
    if aplicados:
        print("Ajustes de anotación aplicados:", ", ".join(f"{k}: {v}" for k, v in aplicados.items()))
    for x in r["sin_tiempo"]:
        print("  sin tiempo:", x)
    return 0


if __name__ == "__main__":
    sys.exit(main())
