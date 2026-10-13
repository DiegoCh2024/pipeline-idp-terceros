# -*- coding: utf-8 -*-
"""
Acuerdo entre dos personas que etiquetan los mismos documentos (coeficiente kappa de Cohen), para el control de calidad de la
verdad de referencia (docs/protocolo-evaluacion.md y Apéndice C de la tesis). Criterio: kappa de 0,80 o más; por debajo se
revisa el procedimiento antes de seguir.

Dos modos:
  comprobacion    cada persona compara, campo por campo, el valor registrado con el visible en el documento y juzga «coincide» o
                  «no coincide»; el kappa se calcula sobre esos juicios. Archivo CSV: doc_id, campo, persona_a, persona_b.
  transcripciones dos personas transcriben de forma independiente los mismos campos (dos plantillas de verificación); se informa el
                  porcentaje de acuerdo en el valor con su intervalo de Wilson y el kappa sobre «ausente» o «presente».

Los desacuerdos se listan por código de documento y campo (nunca el valor): los resuelve una tercera persona mirando el documento.

Uso:
    python scripts/evaluacion/acuerdo_anotadores.py comprobacion juicios.csv
    python scripts/evaluacion/acuerdo_anotadores.py transcripciones persona_a.xlsx persona_b.xlsx
"""
import argparse
import csv
import importlib.util
import io
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))


def _cargar(nombre, ruta):
    spec = importlib.util.spec_from_file_location(nombre, ruta)
    modulo = importlib.util.module_from_spec(spec)
    sys.modules[nombre] = modulo
    spec.loader.exec_module(modulo)
    return modulo


est = _cargar("estadistica", os.path.join(AQUI, "estadistica.py"))
oe4 = _cargar("evaluar_oe4", os.path.join(RAIZ, "scripts", "evaluar_oe4.py"))

UMBRAL_KAPPA = 0.80
COINCIDE = {"coincide", "si", "sí", "1", "true"}
NO_COINCIDE = {"no coincide", "no", "0", "false"}


def kappa_de_cohen(a, b):
    """Kappa de Cohen de dos listas de etiquetas del mismo largo. Devuelve n, acuerdo observado, acuerdo esperado por azar y
    kappa; si todas las etiquetas de las dos personas son una sola categoría, el kappa no está definido (None) y se dice."""
    if len(a) != len(b):
        raise ValueError("las dos personas deben juzgar los mismos elementos")
    n = len(a)
    if n == 0:
        return {"n": 0, "acuerdo": None, "esperado": None, "kappa": None, "nota": "sin elementos"}
    observado = sum(1 for x, y in zip(a, b) if x == y) / n
    categorias = set(a) | set(b)
    esperado = sum((sum(1 for x in a if x == c) / n) * (sum(1 for y in b if y == c) / n) for c in categorias)
    if esperado >= 1.0:
        return {"n": n, "acuerdo": observado, "esperado": esperado, "kappa": None,
                "nota": "todas las etiquetas son iguales: el kappa no está definido (el acuerdo observado es del 100 %)"}
    return {"n": n, "acuerdo": observado, "esperado": esperado, "kappa": (observado - esperado) / (1 - esperado), "nota": ""}


def _juicio(texto):
    t = str(texto).strip().lower()
    if t in COINCIDE:
        return "coincide"
    if t in NO_COINCIDE:
        return "no coincide"
    raise ValueError(f"juicio no reconocido: {texto!r} (use «coincide» o «no coincide»)")


def comprobacion(filas):
    """filas: dicts con doc_id, campo, persona_a y persona_b. Devuelve el kappa y la lista de desacuerdos."""
    a, b, desacuerdos = [], [], []
    for f in filas:
        ja, jb = _juicio(f["persona_a"]), _juicio(f["persona_b"])
        a.append(ja)
        b.append(jb)
        if ja != jb:
            desacuerdos.append((f["doc_id"], f["campo"]))
    r = kappa_de_cohen(a, b)
    r["desacuerdos"] = desacuerdos
    r["no_coincide_para_alguna"] = sum(1 for x, y in zip(a, b) if "no coincide" in (x, y))
    return r


def _tabla(datos):
    """{(doc_id, campo): (estado, valor normalizado)} de una plantilla de verificación."""
    salida = {}
    for f in datos.get("Campos_verificados", []):
        valor = f.get("valor_verificado")
        estado = str(f.get("estado") or "").strip().lower() or ("verificado" if valor not in (None, "") else "pendiente")
        salida[(str(f["doc_id"]), f["campo"])] = (estado, oe4.normalizar(f["campo"], valor))
    return salida


def transcripciones(datos_a, datos_b):
    """Compara dos transcripciones independientes de los mismos campos."""
    ta, tb = _tabla(datos_a), _tabla(datos_b)
    comunes = sorted(set(ta) & set(tb))
    comparables = [k for k in comunes if ta[k][0] != "pendiente" and tb[k][0] != "pendiente"]
    iguales, desacuerdos = 0, []
    for k in comparables:
        if ta[k][1] == tb[k][1]:
            iguales += 1
        else:
            desacuerdos.append(k)
    presencia = kappa_de_cohen([ta[k][0] == "ausente" for k in comparables], [tb[k][0] == "ausente" for k in comparables])
    return {"campos_comunes": len(comunes), "comparados": len(comparables), "pendientes": len(comunes) - len(comparables),
            "solo_en_uno": len(set(ta) ^ set(tb)), "iguales": iguales, "acuerdo": iguales / len(comparables) if comparables else None,
            "acuerdo_ic": est.wilson(iguales, len(comparables)), "kappa_presencia": presencia, "desacuerdos": desacuerdos}


def _p(x, dec=3):
    return "—" if x is None else f"{x:.{dec}f}".replace(".", ",")


def veredicto(kappa):
    if kappa is None:
        return "kappa no definido"
    return "cumple el criterio (kappa >= 0,80)" if kappa >= UMBRAL_KAPPA else "NO cumple el criterio: revise el procedimiento antes de seguir"


def informe_comprobacion(r):
    s = ["# Acuerdo entre anotadores: comprobación", "",
         f"- Elementos juzgados: {r['n']}. Acuerdo observado: {_p(r['acuerdo'])}; esperado por azar: {_p(r['esperado'])}.",
         f"- Kappa de Cohen: {_p(r['kappa'])}: {veredicto(r['kappa'])}." + (f" {r['nota']}." if r["nota"] else ""),
         f"- Elementos en que al menos una persona vio una diferencia: {r['no_coincide_para_alguna']}.", ""]
    s += [f"## Desacuerdos para una tercera persona ({len(r['desacuerdos'])})", ""] + [f"- {d} · {c}" for d, c in r["desacuerdos"]]
    return "\n".join(s) + "\n"


def informe_transcripciones(r):
    s = ["# Acuerdo entre anotadores: transcripciones independientes", "",
         f"- Campos comparados: {r['comparados']} (pendientes en alguna: {r['pendientes']}; solo en una de las plantillas: {r['solo_en_uno']}).",
         f"- Acuerdo en el valor: {_p(r['acuerdo'])} ({r['iguales']} de {r['comparados']}), intervalo de Wilson del 95 % "
         f"{_p(r['acuerdo_ic'][0])} a {_p(r['acuerdo_ic'][1])}.",
         f"- Kappa sobre «el documento no trae el campo»: {_p(r['kappa_presencia']['kappa'])}"
         + (f" ({r['kappa_presencia']['nota']})" if r["kappa_presencia"]["nota"] else "") + ".", "",
         f"## Desacuerdos para una tercera persona ({len(r['desacuerdos'])})", ""] + [f"- {d} · {c}" for d, c in r["desacuerdos"]]
    return "\n".join(s) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="modo", required=True)
    c = sub.add_parser("comprobacion")
    c.add_argument("csv")
    t = sub.add_parser("transcripciones")
    t.add_argument("persona_a")
    t.add_argument("persona_b")
    parser.add_argument("--salida", default=None)
    args = parser.parse_args(argv)
    try:
        if args.modo == "comprobacion":
            with io.open(args.csv, encoding="utf-8", newline="") as f:
                texto = informe_comprobacion(comprobacion(list(csv.DictReader(f))))
        else:
            texto = informe_transcripciones(transcripciones(oe4.cargar_verificacion(args.persona_a), oe4.cargar_verificacion(args.persona_b)))
    except (ValueError, KeyError) as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 1
    if args.salida:
        io.open(args.salida, "w", encoding="utf-8", newline="\n").write(texto)
        print(f"Informe escrito en {args.salida}")
    else:
        sys.stdout.reconfigure(encoding="utf-8")
        print(texto)
    return 0


if __name__ == "__main__":
    sys.exit(main())
