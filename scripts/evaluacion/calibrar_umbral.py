# -*- coding: utf-8 -*-
"""
Calibración del puntaje y del umbral de aprobación automática (C2 y C3 del plan de cierre de brechas).

El enrutamiento es un problema de clasificación: el puntaje de un trámite debe separar los que salieron correctos de los que
salieron con algún error. Cada conjunto cumple un papel distinto:

  desarrollo  el puntaje se compara con el resultado (curva de confiabilidad, Brier, ROC, precisión-recall) y se elige el umbral;
  reservado   solo se usa para reportar el desempeño del umbral ya elegido, UNA vez.

Un trámite es correcto si todos sus campos críticos coinciden con el valor verificado, e incorrecto si al menos uno no.

El umbral recomendado es el menor, entre 80 y 99, cuya tasa de falsas aprobaciones automáticas (trámites incorrectos entre los
aprobados) no pasa del máximo que fija el autor (por defecto 2 %: de cada 50 trámites que se aprueban solos, a lo sumo uno
tiene un error). El criterio de costo: una aprobación equivocada escribe en el maestro de terceros un dato malo que se propaga a
pagos y reportes, y se descubre tarde; una revisión de más cuesta unos minutos de una persona.

Entrada: un CSV con las columnas  id, conjunto (desarrollo o reservado), origen (real o sintetico), puntaje (0 a 100),
correcto (1 o 0) y, si se tienen, campos_ajustados y campos_corregidos_revisor.

Uso:
    python scripts/evaluacion/calibrar_umbral.py tramites.csv [--max-falsas 0.02] [--salida resultados/oe4_calibracion.md]
        [--aplicar-a-reservado]      # exige la etiqueta evaluacion-congelada y se puede hacer UNA sola vez
No cambia config/parametros.yaml: el umbral lo aprueba el autor.
"""
import argparse
import csv
import importlib.util
import io
import json
import os
import sys
from datetime import datetime

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))


def _cargar(nombre, ruta):
    spec = importlib.util.spec_from_file_location(nombre, ruta)
    modulo = importlib.util.module_from_spec(spec)
    sys.modules[nombre] = modulo
    spec.loader.exec_module(modulo)
    return modulo


est = _cargar("estadistica", os.path.join(AQUI, "estadistica.py"))
verificar_congelamiento = _cargar("verificar_congelamiento", os.path.join(AQUI, "verificar_congelamiento.py"))

UMBRALES = list(range(80, 100))
MAXIMO_FALSAS_POR_DEFECTO = 0.02
RUTA_BLOQUEO = os.path.join(RAIZ, "resultados", "umbral_aplicado_a_reservado.json")


class YaAplicado(Exception):
    """El umbral ya se aplicó al conjunto reservado: hacerlo otra vez lo convertiría en conjunto de desarrollo."""


# ---------------------------------------------------------------------------------------------
# Etiqueta y lectura
# ---------------------------------------------------------------------------------------------

def etiquetar_tramite(gold, pred, campos_criticos):
    """1 si todos los campos críticos que trae el documento coinciden con el valor verificado; 0 si al menos uno no.
    gold y pred: {campo: valor} del trámite. Un campo que el documento no trae no cuenta. Usa la misma normalización que
    la evaluación de la extracción."""
    oe4 = _cargar("evaluar_oe4", os.path.join(RAIZ, "scripts", "evaluar_oe4.py"))
    for campo in campos_criticos:
        g = oe4.normalizar(campo, gold.get(campo))
        if g is None:
            continue
        if oe4.normalizar(campo, pred.get(campo)) != g:
            return 0
    return 1


def leer_tramites(ruta):
    """Lee el CSV y valida cada fila; informa todos los problemas a la vez."""
    problemas, tramites = [], []
    with io.open(ruta, encoding="utf-8", newline="") as f:
        for n, fila in enumerate(csv.DictReader(f), 2):
            try:
                t = {"id": fila["id"], "conjunto": fila["conjunto"].strip().lower(), "origen": fila["origen"].strip().lower(),
                     "puntaje": float(str(fila["puntaje"]).replace(",", ".")), "correcto": int(fila["correcto"])}
            except (KeyError, ValueError) as e:
                problemas.append(f"fila {n}: {e!r}")
                continue
            if t["conjunto"] not in ("desarrollo", "reservado"):
                problemas.append(f"fila {n}: conjunto {t['conjunto']!r}")
            if t["origen"] not in ("real", "sintetico"):
                problemas.append(f"fila {n}: origen {t['origen']!r}")
            if not 0 <= t["puntaje"] <= 100:
                problemas.append(f"fila {n}: el puntaje debe estar entre 0 y 100")
            if t["correcto"] not in (0, 1):
                problemas.append(f"fila {n}: correcto debe ser 0 o 1")
            for extra in ("campos_ajustados", "campos_corregidos_revisor"):
                if (fila.get(extra) or "").strip():
                    t[extra] = int(fila[extra])
            tramites.append(t)
    if problemas:
        raise ValueError("CSV con problemas:\n  - " + "\n  - ".join(problemas))
    return tramites


# ---------------------------------------------------------------------------------------------
# Calibración en desarrollo
# ---------------------------------------------------------------------------------------------

def barrido_de_umbrales(tramites, umbrales=UMBRALES):
    """Por cada umbral: aprobados solos, falsas aprobaciones, su tasa (con Wilson) y la proporción de revisiones evitadas."""
    n = len(tramites)
    incorrectos = sum(1 for t in tramites if t["correcto"] == 0)
    filas = []
    for u in umbrales:
        aprobados = [t for t in tramites if t["puntaje"] >= u]
        falsas = sum(1 for t in aprobados if t["correcto"] == 0)
        filas.append({
            "umbral": u, "aprobados": len(aprobados), "falsas_aprobaciones": falsas,
            "tasa_falsas": falsas / len(aprobados) if aprobados else None,
            "tasa_falsas_ic": est.wilson(falsas, len(aprobados)),
            "incorrectos_detenidos": (incorrectos - falsas) / incorrectos if incorrectos else None,
            "revisiones_evitadas": len(aprobados) / n if n else None,
        })
    return filas


def umbral_recomendado(barrido, max_falsas=MAXIMO_FALSAS_POR_DEFECTO):
    """El menor umbral con al menos un trámite aprobado y tasa de falsas aprobaciones <= max_falsas; None si ninguno cumple."""
    for fila in barrido:
        if fila["aprobados"] > 0 and fila["tasa_falsas"] <= max_falsas:
            return fila
    return None


def calibrar_desarrollo(tramites, max_falsas=MAXIMO_FALSAS_POR_DEFECTO):
    """Relación entre el puntaje y el error en el conjunto de desarrollo, y el umbral que se recomienda."""
    puntajes = [t["puntaje"] for t in tramites]
    etiquetas = [t["correcto"] for t in tramites]
    prob = [p / 100 for p in puntajes]
    barrido = barrido_de_umbrales(tramites)
    return {
        "n": len(tramites), "correctos": sum(etiquetas), "incorrectos": len(etiquetas) - sum(etiquetas),
        "brier": est.brier(prob, etiquetas),
        "brier_sin_informacion": est.brier([sum(etiquetas) / len(etiquetas)] * len(etiquetas), etiquetas) if etiquetas else None,
        "auc": est.auc(puntajes, etiquetas),
        "confiabilidad": est.curva_de_confiabilidad(prob, etiquetas) if len(tramites) >= 10 else [],
        "precision_recall": est.curva_precision_recall(puntajes, etiquetas),
        "barrido": barrido,
        "recomendado": umbral_recomendado(barrido, max_falsas),
        "max_falsas": max_falsas,
    }


def calibrar_por_origen(tramites, max_falsas=MAXIMO_FALSAS_POR_DEFECTO):
    """Lo mismo para todo el desarrollo y por separado para los reales y los sintéticos (no se mezclan en el informe)."""
    desarrollo = [t for t in tramites if t["conjunto"] == "desarrollo"]
    salida = {"todos": calibrar_desarrollo(desarrollo, max_falsas)} if desarrollo else {}
    for origen in ("real", "sintetico"):
        sub = [t for t in desarrollo if t["origen"] == origen]
        if sub:
            salida[origen] = calibrar_desarrollo(sub, max_falsas)
    return salida


def penalizacion_por_campos_ajustados(tramites):
    """¿Los trámites con campos corregidos a mano salen más veces con error? Descriptivo, con Wilson; no prueba causalidad."""
    con = [t for t in tramites if t.get("campos_corregidos_revisor", t.get("campos_ajustados", 0)) > 0]
    sin = [t for t in tramites if t.get("campos_corregidos_revisor", t.get("campos_ajustados", 0)) == 0]
    if not any(("campos_corregidos_revisor" in t or "campos_ajustados" in t) for t in tramites):
        return None
    def tasa(g):
        e = sum(1 for t in g if t["correcto"] == 0)
        return {"n": len(g), "con_error": e, "tasa": e / len(g) if g else None, "ic": est.wilson(e, len(g))}
    return {"con_ajustes": tasa(con), "sin_ajustes": tasa(sin)}


# ---------------------------------------------------------------------------------------------
# Conjunto reservado: una sola vez
# ---------------------------------------------------------------------------------------------

def aplicar_a_reservado(tramites, umbral):
    """Matriz de confusión del umbral elegido sobre el conjunto reservado, con intervalos de Wilson."""
    reservado = [t for t in tramites if t["conjunto"] == "reservado"]
    aprobados = [t for t in reservado if t["puntaje"] >= umbral]
    revision = [t for t in reservado if t["puntaje"] < umbral]
    m = {"aprobado_correcto": sum(1 for t in aprobados if t["correcto"] == 1),
         "aprobado_incorrecto": sum(1 for t in aprobados if t["correcto"] == 0),
         "revision_correcto": sum(1 for t in revision if t["correcto"] == 1),
         "revision_incorrecto": sum(1 for t in revision if t["correcto"] == 0)}
    n = len(reservado)
    incorrectos = m["aprobado_incorrecto"] + m["revision_incorrecto"]
    m.update({
        "n": n, "umbral": umbral, "aprobados": len(aprobados),
        "tasa_falsas": m["aprobado_incorrecto"] / len(aprobados) if aprobados else None,
        "tasa_falsas_ic": est.wilson(m["aprobado_incorrecto"], len(aprobados)),
        "incorrectos_detenidos": m["revision_incorrecto"] / incorrectos if incorrectos else None,
        "incorrectos_detenidos_ic": est.wilson(m["revision_incorrecto"], incorrectos),
        "revisiones_evitadas": len(aprobados) / n if n else None,
        "revisiones_evitadas_ic": est.wilson(len(aprobados), n),
        "correctos_enviados_a_revision": m["revision_correcto"],
    })
    return m


def registrar_aplicacion(umbral, ruta=None, commit=None):
    """Deja constancia de que el umbral se aplicó al conjunto reservado. Una segunda vez falla."""
    ruta = ruta or RUTA_BLOQUEO
    if os.path.exists(ruta):
        raise YaAplicado(f"El umbral ya se aplicó al conjunto reservado ({ruta}). Repetirlo lo convierte en conjunto de desarrollo.")
    os.makedirs(os.path.dirname(os.path.abspath(ruta)), exist_ok=True)
    with io.open(ruta, "w", encoding="utf-8") as f:
        json.dump({"umbral": umbral, "fecha": datetime.now().isoformat(timespec="seconds"), "commit_congelado": commit}, f, indent=1)


# ---------------------------------------------------------------------------------------------
# Informe
# ---------------------------------------------------------------------------------------------

def _p(x, dec=3):
    return "—" if x is None else f"{x:.{dec}f}".replace(".", ",")


def _pct(x):
    return "—" if x is None else f"{100 * x:.1f} %".replace(".", ",")


def _ic(par):
    return "—" if par is None or par[0] is None else f"{_pct(par[0])} a {_pct(par[1])}"


def informe_md(desarrollo, reservado=None, penalizacion=None):
    salida = ["# Calibración del puntaje y del umbral (C2 y C3)", "",
              "El puntaje se construye con confianzas fijas que asigna el propio extractor, no con errores medidos. Este informe mide "
              "cuánto se parece a la probabilidad de que el trámite sea correcto, y elige el umbral con un criterio de costo "
              "explícito. No cambia `config/parametros.yaml`: el umbral lo aprueba el autor.", ""]
    for nombre, d in desarrollo.items():
        titulo = {"todos": "Todo el desarrollo", "real": "Desarrollo: documentos reales", "sintetico": "Desarrollo: documentos sintéticos"}[nombre]
        salida += [f"## {titulo}", "",
                   f"{d['n']} trámites: {d['correctos']} correctos y {d['incorrectos']} incorrectos.", "",
                   f"- Brier del puntaje: {_p(d['brier'])} (sin información, con la proporción de correctos: {_p(d['brier_sin_informacion'])}). "
                   "Un Brier peor que el de «sin información» dice que el puntaje no sirve como probabilidad.",
                   f"- Área bajo la curva ROC del puntaje frente al acierto: {_p(d['auc'])} (0,5 es azar; 1 separa perfectamente).", ""]
        if d["confiabilidad"]:
            salida += ["### Curva de confiabilidad (deciles del puntaje)", "",
                       "| Decil | Trámites | Puntaje promedio | Proporción correcta |", "|---|---|---|---|"]
            for f in d["confiabilidad"]:
                salida.append(f"| {f['grupo']} | {f['n']} | {_pct(f['predicho'])} | {_pct(f['observado'])} |")
            salida.append("")
        salida += ["### Barrido de umbrales", "",
                   "| Umbral | Aprobados solos | Falsas aprobaciones | Tasa de falsas (IC 95 %) | Incorrectos detenidos | Revisiones evitadas |",
                   "|---|---|---|---|---|---|"]
        for f in d["barrido"]:
            salida.append(f"| {f['umbral']} | {f['aprobados']} | {f['falsas_aprobaciones']} | {_pct(f['tasa_falsas'])} ({_ic(f['tasa_falsas_ic'])}) | "
                          f"{_pct(f['incorrectos_detenidos'])} | {_pct(f['revisiones_evitadas'])} |")
        r = d["recomendado"]
        salida += ["", f"**Umbral recomendado** (el menor con tasa de falsas aprobaciones de {_pct(d['max_falsas'])} o menos): " +
                   (f"{r['umbral']} (tasa {_pct(r['tasa_falsas'])}, intervalo {_ic(r['tasa_falsas_ic'])}, revisiones evitadas {_pct(r['revisiones_evitadas'])})."
                    if r else "ninguno. Ningún umbral entre 80 y 99 mantiene la tasa de falsas aprobaciones por debajo del máximo: "
                              "el puntaje no discrimina bien entre trámites correctos e incorrectos. Es un hallazgo legítimo; como trabajo futuro, "
                              "reemplazar las confianzas fijas por confianzas medidas (tasas de acierto por campo y fuente estimadas en desarrollo)."), ""]
        if r and r["tasa_falsas_ic"][1] is not None and r["tasa_falsas_ic"][1] > d["max_falsas"]:
            salida += [f"> El límite superior del intervalo ({_pct(r['tasa_falsas_ic'][1])}) supera el máximo: con tan pocos aprobados, la "
                       "tasa observada no garantiza que la verdadera esté por debajo.", ""]
    if penalizacion:
        c, s = penalizacion["con_ajustes"], penalizacion["sin_ajustes"]
        salida += ["## Campos corregidos a mano", "",
                   f"- Con campos corregidos por el revisor: {c['n']} trámites, {c['con_error']} con error ({_pct(c['tasa'])}, IC {_ic(c['ic'])}).",
                   f"- Sin campos corregidos: {s['n']} trámites, {s['con_error']} con error ({_pct(s['tasa'])}, IC {_ic(s['ic'])}).",
                   "Descriptivo: no prueba que la penalización por campo ajustado esté bien calibrada.", ""]
    if reservado:
        r = reservado
        salida += ["## Conjunto reservado (el umbral se aplicó una sola vez)", "",
                   f"Umbral aplicado: {r['umbral']}. {r['n']} trámites.", "",
                   "| | Correcto | Incorrecto |", "|---|---|---|",
                   f"| Aprobado solo | {r['aprobado_correcto']} | {r['aprobado_incorrecto']} |",
                   f"| Enviado a revisión | {r['revision_correcto']} | {r['revision_incorrecto']} |", "",
                   f"- Falsas aprobaciones entre los aprobados: {_pct(r['tasa_falsas'])} (IC {_ic(r['tasa_falsas_ic'])}).",
                   f"- Trámites incorrectos que la regla detuvo: {_pct(r['incorrectos_detenidos'])} (IC {_ic(r['incorrectos_detenidos_ic'])}).",
                   f"- Revisiones evitadas: {_pct(r['revisiones_evitadas'])} (IC {_ic(r['revisiones_evitadas_ic'])}).", ""]
    salida += ["## Secuencia del umbral", "",
               "95 % (propuesta inicial) → 92 % (decisión del 11 de octubre de 2026, después de ver que los trámites con transferencia "
               "daban 94,8 %) → umbral derivado de este informe, si el autor lo aprueba. El informe final cuenta la secuencia completa. "
               "Hay dos salidas honestas: declarar el 95 % como umbral preregistrado y reportar lo que pasó con él, o declarar el 92 % "
               "como exploratorio y reemplazarlo por el derivado aquí."]
    return "\n".join(salida) + "\n"


# ---------------------------------------------------------------------------------------------
# Línea de comandos
# ---------------------------------------------------------------------------------------------

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("tramites")
    parser.add_argument("--max-falsas", type=float, default=MAXIMO_FALSAS_POR_DEFECTO)
    parser.add_argument("--salida", default=os.path.join(RAIZ, "resultados", "oe4_calibracion.md"))
    parser.add_argument("--aplicar-a-reservado", action="store_true")
    parser.add_argument("--umbral", type=int, help="umbral a aplicar al reservado (por defecto, el recomendado en desarrollo)")
    args = parser.parse_args(argv)

    tramites = leer_tramites(args.tramites)
    desarrollo = calibrar_por_origen(tramites, args.max_falsas)
    if not desarrollo:
        print("El archivo no tiene trámites de desarrollo.", file=sys.stderr)
        return 1
    reservado = None
    if args.aplicar_a_reservado:
        commit = verificar_congelamiento.exigir()
        umbral = args.umbral or (desarrollo["todos"]["recomendado"] or {}).get("umbral")
        if umbral is None:
            print("Ningún umbral cumple el criterio en desarrollo: no hay umbral que aplicar al reservado.", file=sys.stderr)
            return 1
        try:
            registrar_aplicacion(umbral, commit=commit)
        except YaAplicado as e:
            print(str(e), file=sys.stderr)
            return 4
        reservado = aplicar_a_reservado(tramites, umbral)
    informe = informe_md(desarrollo, reservado, penalizacion_por_campos_ajustados([t for t in tramites if t["conjunto"] == "desarrollo"]))
    os.makedirs(os.path.dirname(os.path.abspath(args.salida)), exist_ok=True)
    io.open(args.salida, "w", encoding="utf-8", newline="\n").write(informe)
    print(f"Informe escrito en {args.salida}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
