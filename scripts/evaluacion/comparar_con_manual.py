# -*- coding: utf-8 -*-
"""
Comparación pareada del prototipo con el procesamiento manual sobre el conjunto de prueba (C1 y M3 del plan de cierre de brechas).

Cada campo de cada documento es un par (prototipo, manual) con resultado acierto o fallo frente a la verdad de referencia, con las
mismas reglas de comparación de la evaluación (`evaluar_oe4.normalizar`). Sobre los pares discordantes se aplica la prueba de
McNemar exacta (binomial bilateral con p = 0,5), en el conjunto y en los campos de alto riesgo de la Tabla 3 de la tesis. La
diferencia de exactitud lleva un intervalo bootstrap que remuestrea documentos, porque los campos de un mismo documento no son
independientes. Por campo se informa la tabla de cuatro casillas, sin contraste, para no multiplicar las pruebas.

Entrada: la plantilla de verificación, con
  Campos_verificados   la verdad de referencia (un campo «ausente» no se compara);
  Digitacion_manual    lo que quedó digitado en el sistema para esos mismos documentos: doc_id, campo, valor_digitado. Una celda
                       vacía es un fallo (el dato existía y no se digitó); un campo sin fila no se compara y se cuenta;
y la carpeta con un JSON por documento que deja `python scripts/evaluar_oe4.py extraer`.

El informe no imprime ningún valor ni código de documento.

Uso:
    python scripts/evaluacion/comparar_con_manual.py verificacion.xlsx carpeta_json [--salida resultados/oe4_manual.md]
        [--sin-congelamiento]    # solo para ensayos con datos sintéticos; el informe lo declara «no es una evaluación válida»
"""
import argparse
import importlib.util
import io
import os
import sys
from collections import defaultdict

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))


def _cargar(nombre, ruta):
    spec = importlib.util.spec_from_file_location(nombre, ruta)
    modulo = importlib.util.module_from_spec(spec)
    sys.modules[nombre] = modulo
    spec.loader.exec_module(modulo)
    return modulo


oe4 = _cargar("evaluar_oe4", os.path.join(RAIZ, "scripts", "evaluar_oe4.py"))
est = _cargar("estadistica", os.path.join(AQUI, "estadistica.py"))
verificar_congelamiento = _cargar("verificar_congelamiento", os.path.join(AQUI, "verificar_congelamiento.py"))

REMUESTREOS = 2000
SEMILLA = 2026
ALFA = 0.05
# Campos de alto riesgo (Tabla 3 de la tesis) entre los campos críticos de la evaluación. Los representantes legales se evalúan
# aparte, como personas capturadas.
ALTO_RIESGO = {"rut": {"nit", "dv"}, "camara_comercio": {"nit"},
               "certificacion_bancaria": {"numero_cuenta", "numero_identificacion_titular", "nombre_titular"}}


def pares(documentos, gold, pred, manual):
    """Lista de pares comparables (documento, tipo, campo, prototipo acierta, manual acierta) y el número de campos con valor en el
    documento que no tienen fila de digitación."""
    tipo_de = {d["doc_id"]: d.get("tipo_documento") for d in documentos}
    salida, sin_digitacion = [], 0
    for (doc, campo), valor in sorted(gold.items(), key=lambda kv: (str(kv[0][0]), str(kv[0][1]))):
        verdad = oe4.normalizar(campo, valor)
        if verdad is None or doc not in tipo_de:
            continue                                   # el documento no trae el campo: no hay acierto ni fallo que contar
        if (doc, campo) not in manual:
            sin_digitacion += 1
            continue
        salida.append({"doc": doc, "tipo": tipo_de[doc], "campo": campo,
                       "prototipo": oe4.normalizar(campo, pred.get((doc, campo))) == verdad,
                       "manual": oe4.normalizar(campo, manual.get((doc, campo))) == verdad})
    return salida, sin_digitacion


def _casillas(lista):
    return {"pares": len(lista),
            "ambos_aciertan": sum(1 for x in lista if x["prototipo"] and x["manual"]),
            "solo_prototipo": sum(1 for x in lista if x["prototipo"] and not x["manual"]),
            "solo_manual": sum(1 for x in lista if not x["prototipo"] and x["manual"]),
            "ambos_fallan": sum(1 for x in lista if not x["prototipo"] and not x["manual"])}


def _diferencia(lista):
    if not lista:
        return None
    return (sum(1 for x in lista if x["prototipo"]) - sum(1 for x in lista if x["manual"])) / len(lista)


def contrastar(lista, remuestreos=REMUESTREOS, semilla=SEMILLA):
    """Tabla de cuatro casillas, McNemar exacta y diferencia de exactitud (prototipo menos manual) con su intervalo."""
    t = _casillas(lista)
    if not lista:
        return dict(t, p=None, exactitud_prototipo=None, exactitud_manual=None, diferencia=None, diferencia_ic=(None, None))
    discordantes = t["solo_prototipo"] + t["solo_manual"]
    t["p"] = est.prueba_binomial(min(t["solo_prototipo"], t["solo_manual"]), discordantes) if discordantes else 1.0
    t["exactitud_prototipo"] = (t["ambos_aciertan"] + t["solo_prototipo"]) / t["pares"]
    t["exactitud_manual"] = (t["ambos_aciertan"] + t["solo_manual"]) / t["pares"]
    t["diferencia"] = _diferencia(lista)
    por_doc = defaultdict(list)
    for x in lista:
        por_doc[x["doc"]].append(x)
    t["documentos"] = len(por_doc)
    t["diferencia_ic"] = est.bootstrap(list(por_doc.values()), lambda docs: _diferencia([x for d in docs for x in d]),
                                       remuestreos, semilla)
    return t


def analizar(documentos, gold, pred, manual, remuestreos=REMUESTREOS, semilla=SEMILLA):
    lista, sin_digitacion = pares(documentos, gold, pred, manual)
    riesgo = [x for x in lista if x["campo"] in ALTO_RIESGO.get(x["tipo"], set())]
    por_campo = defaultdict(list)
    for x in lista:
        por_campo[x["campo"]].append(x)
    return {"conjunto": contrastar(lista, remuestreos, semilla),
            "alto_riesgo": contrastar(riesgo, remuestreos, semilla),
            "por_campo": {c: _casillas(v) for c, v in sorted(por_campo.items())},
            "campos_sin_digitacion": sin_digitacion,
            "documentos_comparados": len({x["doc"] for x in lista}),
            "pruebas_realizadas": 2}


def _p(x, dec=3):
    return "—" if x is None else f"{x:.{dec}f}".replace(".", ",")


def _bloque(titulo, t):
    if not t["pares"]:
        return [f"### {titulo}", "", "No hay pares comparables.", ""]
    discordantes = t["solo_prototipo"] + t["solo_manual"]
    if not discordantes:
        lectura = "No hay pares discordantes: no hay diferencia que contrastar."
    elif t["p"] < ALFA:
        favor = "del prototipo" if t["solo_prototipo"] > t["solo_manual"] else "del procesamiento manual"
        lectura = f"La diferencia es significativa (α = 0,05) a favor {favor}."
    else:
        lectura = ("La diferencia no es significativa (α = 0,05). Eso no demuestra que sean equivalentes: la estimación y su "
                   "intervalo dicen cuánto podrían diferir.")
    return [f"### {titulo}", "",
            f"- Pares comparados: {t['pares']}, de {t['documentos']} documentos.",
            "", "| | Manual acierta | Manual falla |", "|---|---|---|",
            f"| **Prototipo acierta** | {t['ambos_aciertan']} | {t['solo_prototipo']} |",
            f"| **Prototipo falla** | {t['solo_manual']} | {t['ambos_fallan']} |", "",
            f"- Exactitud del prototipo: {_p(t['exactitud_prototipo'])}; del procesamiento manual: {_p(t['exactitud_manual'])}.",
            f"- Diferencia (prototipo menos manual): {_p(t['diferencia'])}; intervalo bootstrap del 95 % sobre los documentos: "
            f"{_p(t['diferencia_ic'][0])} a {_p(t['diferencia_ic'][1])}.",
            f"- McNemar exacta sobre los {discordantes} pares discordantes: p = {_p(t['p'], 4)}. {lectura}", ""]


def informe_md(r, valido=True):
    s = ["# Prototipo frente al procesamiento manual (OE4)", ""]
    if not valido:
        s += ["**Ensayo: no es una evaluación válida.** Se corrió sin exigir el código congelado (datos sintéticos).", ""]
    if not r["conjunto"]["pares"]:
        s += ["No hay digitación manual que comparar: la hoja `Digitacion_manual` no tiene filas para los campos verificados. No se "
              "calcula ninguna prueba.", ""]
        return "\n".join(s) + "\n"
    s += ["Cada campo de cada documento es un par (prototipo, manual), con acierto o fallo frente a la verdad de referencia y las "
          "mismas reglas de comparación de la evaluación. Prueba de McNemar exacta, bilateral, sobre los pares discordantes. Pruebas "
          f"realizadas: {r['pruebas_realizadas']} (el conjunto y los campos de alto riesgo).", "",
          f"- Documentos comparados: {r['documentos_comparados']}.",
          f"- Campos con valor en el documento y sin fila de digitación manual, que no se comparan: {r['campos_sin_digitacion']}.", ""]
    s += _bloque("Todos los campos comparados", r["conjunto"])
    s += _bloque("Campos de alto riesgo", r["alto_riesgo"])
    s += ["### Por campo (descriptivo, sin contraste)", "",
          "| Campo | Pares | Ambos aciertan | Solo el prototipo | Solo lo manual | Ambos fallan |", "|---|---|---|---|---|---|"]
    for campo, t in r["por_campo"].items():
        s.append(f"| {campo} | {t['pares']} | {t['ambos_aciertan']} | {t['solo_prototipo']} | {t['solo_manual']} | {t['ambos_fallan']} |")
    s += ["", "## Notas", "",
          "- Lo manual es lo que quedó digitado en el sistema para esos mismos documentos. Un dato que se actualizó después del "
          "documento no es un error de digitación: esos campos se dejan fuera de la hoja antes de comparar.",
          "- Los campos de un mismo documento no son independientes; por eso el intervalo remuestrea documentos. La prueba de "
          "McNemar los trata como independientes, de modo que su valor p es aproximado.",
          "- Este informe no trae valores ni códigos de documento."]
    return "\n".join(s) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("verificacion")
    parser.add_argument("carpeta_json")
    parser.add_argument("--salida", default=os.path.join(RAIZ, "resultados", "oe4_manual.md"))
    parser.add_argument("--sin-congelamiento", action="store_true")
    parser.add_argument("--remuestreos", type=int, default=REMUESTREOS)
    args = parser.parse_args(argv)
    valido = not args.sin_congelamiento
    if valido:
        verificar_congelamiento.exigir()
    datos = oe4.cargar_verificacion(args.verificacion)
    documentos = datos["Documentos"]
    gold = {(f["doc_id"], f["campo"]): f["valor_verificado"] for f in datos["Campos_verificados"] if f.get("campo")}
    manual = {(f["doc_id"], f["campo"]): f.get("valor_digitado") for f in datos["Digitacion_manual"] if f.get("campo")}
    pred, _ = oe4.predicciones_desde_json(args.carpeta_json, documentos)
    resultado = analizar(documentos, gold, pred, manual, args.remuestreos)
    os.makedirs(os.path.dirname(os.path.abspath(args.salida)), exist_ok=True)
    io.open(args.salida, "w", encoding="utf-8", newline="\n").write(informe_md(resultado, valido))
    print(f"Informe escrito en {args.salida}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
