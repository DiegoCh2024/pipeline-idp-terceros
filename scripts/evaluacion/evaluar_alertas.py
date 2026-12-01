# -*- coding: utf-8 -*-
"""
Alerta de confianza baja en los campos de alto riesgo sobre el conjunto de prueba (Tabla G7 de la tesis).

Los paquetes de salida mandan a revisión humana un campo crítico o una persona leídos con una confianza menor que el umbral de
config/parametros.yaml (paquetes.umbral_confianza_persona, 0,8). Para cada grupo de campos de alto riesgo de la Tabla 3 se
informa:
  casos                    campos verificados (o personas, en los representantes) del grupo
  errores                  los que el prototipo leyó mal o no leyó
  errores señalados        los errores que la alerta mandó a revisión (confianza menor que el umbral)
  enviados a revisión      todos los campos o personas que la alerta manda a revisión, estén bien o mal: la carga de revisión
  errores que pasan        los errores sin alerta: llegarían al ERP sin que nadie los revise

Grupos: NIT con dígito de verificación (RUT); número de cuenta; identificación y nombre del titular (la alerta de confianza no
los cubre: los compara con el RUT otra regla, que esta tabla no mide); representantes legales (personas de la hoja
Personas_verificadas con rol representante; una persona que no se leyó es un error sin alerta).

Usa las mismas reglas de comparación de la evaluación (evaluar_oe4.normalizar). El informe no trae ningún valor ni código.

Uso:
    python scripts/evaluacion/evaluar_alertas.py verificacion.xlsx carpeta_json [--salida resultados/oe4_alertas.md]
        [--sin-congelamiento]
"""
import argparse
import importlib.util
import io
import json
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.join(os.environ.get("IDP_CODIGO") or RAIZ, "src"))
import idp_terceros  # noqa: E402,F401  el prototipo queda fijado en la copia evaluada (IDP_CODIGO) aunque otro script agregue después su src/


def _cargar(nombre, ruta):
    spec = importlib.util.spec_from_file_location(nombre, ruta)
    modulo = importlib.util.module_from_spec(spec)
    sys.modules[nombre] = modulo
    spec.loader.exec_module(modulo)
    return modulo


oe4 = _cargar("evaluar_oe4", os.path.join(RAIZ, "scripts", "evaluar_oe4.py"))
verificar_congelamiento = _cargar("verificar_congelamiento", os.path.join(AQUI, "verificar_congelamiento.py"))

GRUPOS = {
    "nit": ("NIT con dígito de verificación", "rut", ("nit", "dv")),
    "numero_cuenta": ("Número de cuenta", "certificacion_bancaria", ("numero_cuenta",)),
    "titular": ("Identificación y nombre del titular", "certificacion_bancaria", ("numero_identificacion_titular", "nombre_titular")),
}


def umbral():
    from idp_terceros.parametros import PARAMETROS
    return PARAMETROS["paquetes"]["umbral_confianza_persona"]


def _json(carpeta, doc):
    ruta = os.path.join(carpeta, f"{doc}.json")
    if not os.path.exists(ruta):
        return None
    with io.open(ruta, encoding="utf-8") as f:
        return json.load(f)


def evaluar(verificacion, carpeta_json):
    u = umbral()
    datos = oe4.cargar_verificacion(verificacion)
    tipo_de = {d["doc_id"]: d["tipo_documento"] for d in datos["Documentos"]}
    gold = {(f["doc_id"], f["campo"]): f["valor_verificado"] for f in datos["Campos_verificados"] if f.get("campo")}
    resultado = {}
    for clave, (nombre, tipo, campos) in GRUPOS.items():
        c = {"nombre": nombre, "casos": 0, "errores": 0, "errores_senalados": 0, "enviados_a_revision": 0}
        for doc in sorted(d for d, t in tipo_de.items() if t == tipo):
            extraido = _json(carpeta_json, doc)
            if extraido is None:
                continue
            verdad = {k: oe4.normalizar(k, gold.get((doc, k))) for k in campos}
            if any(v is None for v in verdad.values()):
                continue                                      # el documento no trae el campo verificado
            info = {k: (extraido.get("campos") or {}).get(k) or {} for k in campos}
            error = any(oe4.normalizar(k, info[k].get("valor")) != verdad[k] for k in campos)
            confianzas = [info[k].get("confianza") for k in campos if info[k].get("confianza") is not None]
            # El NIT se alerta por la confianza del NIT; la cuenta, por la suya. El titular no tiene alerta de confianza.
            senalado = clave != "titular" and bool(confianzas) and min(confianzas) < u
            c["casos"] += 1
            c["errores"] += error
            c["errores_senalados"] += error and senalado
            c["enviados_a_revision"] += senalado
        resultado[clave] = c

    reps = {"nombre": "Representantes legales", "casos": 0, "errores": 0, "errores_senalados": 0, "enviados_a_revision": 0}
    personas = {}
    for f in datos["Personas_verificadas"]:
        if str(f.get("rol") or "").lower().startswith("representante") and f.get("numero_identificacion") is not None:
            personas.setdefault(f["doc_id"], set()).add(oe4.normalizar("nit", f["numero_identificacion"]))
    for doc, esperadas in sorted(personas.items()):
        extraido = _json(carpeta_json, doc)
        if extraido is None:
            continue
        leidas = {}
        for p in extraido.get("representantes") or []:
            numero = oe4.normalizar("nit", p.get("numero_identificacion"))
            if numero:
                leidas[numero] = p.get("confianza")
        for numero in esperadas:
            reps["casos"] += 1
            conf = leidas.get(numero)
            leida = numero in leidas
            senalada = leida and conf is not None and conf < u
            reps["errores"] += not leida
            reps["enviados_a_revision"] += senalada
    resultado["representantes"] = reps
    for c in resultado.values():
        c["errores_que_pasan"] = c["errores"] - c["errores_senalados"]
    return {"umbral": u, "por_campo": resultado}


def _pct(a, b):
    return "—" if not b else f"{100 * a / b:.0f} %"


def informe_md(r, valido=True):
    s = ["# Alerta de confianza baja en los campos de alto riesgo (Tabla G7)", ""]
    if not valido:
        s += ["**Ensayo: no es una evaluación válida.** Se corrió sin exigir el código congelado.", ""]
    s += [f"Umbral de la alerta: confianza menor que {str(r['umbral']).replace('.', ',')} (config/parametros.yaml).", "",
          "| Campo de alto riesgo | Casos | Errores | Errores señalados (%) | Enviados a revisión (%) | Errores que pasan sin revisión |",
          "|---|---|---|---|---|---|"]
    for c in r["por_campo"].values():
        s.append(f"| {c['nombre']} | {c['casos']} | {c['errores']} | {_pct(c['errores_senalados'], c['errores'])} | "
                 f"{_pct(c['enviados_a_revision'], c['casos'])} | {c['errores_que_pasan']} |")
    s += ["", "## Notas", "",
          "- La identificación y el nombre del titular no tienen alerta de confianza: los compara con el RUT otra regla de los "
          "paquetes, que esta tabla no mide.",
          "- Un representante que el prototipo no leyó cuenta como error sin alerta de confianza (no hay lectura que señalar).",
          "- Este informe no trae valores ni códigos de documento."]
    return "\n".join(s) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("verificacion")
    ap.add_argument("carpeta_json")
    ap.add_argument("--salida", default=os.path.join(RAIZ, "resultados", "oe4_alertas.md"))
    ap.add_argument("--sin-congelamiento", action="store_true")
    args = ap.parse_args(argv)
    valido = not args.sin_congelamiento
    if valido:
        verificar_congelamiento.exigir()
    r = evaluar(args.verificacion, args.carpeta_json)
    os.makedirs(os.path.dirname(os.path.abspath(args.salida)), exist_ok=True)
    io.open(args.salida, "w", encoding="utf-8", newline="\n").write(informe_md(r, valido))
    with io.open(os.path.splitext(args.salida)[0] + ".json", "w", encoding="utf-8", newline="\n") as f:
        json.dump(dict(r, valido=valido), f, ensure_ascii=False, indent=1)
    print(f"Informe escrito en {args.salida}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
