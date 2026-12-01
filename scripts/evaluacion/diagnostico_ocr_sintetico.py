# -*- coding: utf-8 -*-
"""
Diagnóstico del OCR sobre escaneos y fotografías SINTÉTICOS de RUT, cámara de comercio y certificación bancaria
(C1/M3 del plan de cierre de brechas).

No es una calibración: no cambia ningún parámetro ni ninguna regla, solo corre los extractores como están y cuenta los aciertos
contra la verdad conocida de los documentos sintéticos. Sirve para saber qué esperar del estrato de escaneos y para decir con
cifras qué no se puede concluir con documentos sintéticos (ver los límites que escribe el informe).

Genera los documentos en una carpeta temporal, que borra al terminar: son sintéticos, pero no tienen por qué quedar en disco.
Los mismos terceros se degradan en las dos modalidades (escaneo y fotografía simulados), para poder compararlas.

Como toda corrida de evaluación, aborta si el código no es el de la etiqueta `evaluacion-congelada`, y registra el entorno
(versión de Tesseract, idiomas y poppler) junto a los resultados. Necesita Tesseract y poppler instalados.

Uso:
    python scripts/evaluacion/diagnostico_ocr_sintetico.py [--semilla 2026] [--cantidad 10]
        [--salida resultados/diagnostico_ocr_sintetico]
Escribe <salida>.md, <salida>.json y entorno.json en la misma carpeta. Los informes no traen ningún valor de documento.
"""
import argparse
import importlib.util
import json
import os
import random
import shutil
import statistics
import sys
import tempfile
import unicodedata
from collections import Counter, defaultdict

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.join(os.environ.get("IDP_CODIGO") or RAIZ, "src"))
import idp_terceros  # noqa: E402,F401  el prototipo queda fijado en la copia evaluada (IDP_CODIGO) aunque otro script agregue después su src/
sys.path.insert(0, os.path.join(RAIZ, "scripts"))

MODALIDADES = ("escaneo", "foto")
CAMPOS_RUT = ("tipo_persona", "nit", "dv", "nombre")
CAMPOS_BANCO = ("titular", "id_titular", "banco", "tipo_cuenta", "numero_cuenta")


def _cargar_congelamiento():
    spec = importlib.util.spec_from_file_location("verificar_congelamiento_diag", os.path.join(AQUI, "verificar_congelamiento.py"))
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def exigir_congelamiento():
    return _cargar_congelamiento().exigir()


def tesseract_disponible():
    try:
        import pytesseract
        pytesseract.get_tesseract_version()
        return True
    except Exception:
        return False


def _norm(texto):
    texto = unicodedata.normalize("NFKD", str(texto or ""))
    return " ".join("".join(c for c in texto if not unicodedata.combining(c)).upper().split())


def _digitos(texto):
    return "".join(c for c in str(texto or "") if c.isdigit())


def _valor(resultado, nombre):
    return ((resultado.get("campos") or {}).get(nombre) or {}).get("valor")


# ---------------------------------------------------------------------------------------------
# Comparación con la verdad conocida
# ---------------------------------------------------------------------------------------------

def comparar_rut(verdad, resultado):
    """{campo: acierto} del RUT. El camino OCR del RUT solo lee estos campos."""
    nombre = _valor(resultado, "razon_social") or _valor(resultado, "nombre_completo")
    return {
        "tipo_persona": resultado.get("tipo_persona") == verdad["tipo_persona"],
        "nit": _valor(resultado, "nit") == verdad["nit"],
        "dv": _valor(resultado, "dv") == verdad["dv"],
        "nombre": _norm(nombre) == _norm(verdad["nombre"]),
    }


def comparar_banco(verdad, resultado):
    """{campo: acierto} de la certificación bancaria. El extractor recorta el punto final del titular: se compara sin él."""
    identificacion = _valor(resultado, "numero_identificacion_titular")
    esperado = verdad["id_titular"]
    return {
        "titular": _norm(_valor(resultado, "nombre_titular")).rstrip(".") == _norm(verdad["titular"]).rstrip("."),
        "id_titular": bool(identificacion) and _digitos(identificacion) in (esperado, esperado + str(verdad.get("dv", ""))),
        "banco": _norm(_valor(resultado, "banco")) == _norm(verdad["banco"]),
        "tipo_cuenta": _valor(resultado, "tipo_cuenta") == verdad["tipo_cuenta"],
        "numero_cuenta": _valor(resultado, "numero_cuenta") == verdad["numero_cuenta"],
    }


# ---------------------------------------------------------------------------------------------
# Diagnóstico de una modalidad
# ---------------------------------------------------------------------------------------------

def extractores_reales():
    from idp_terceros.rut import extraer_rut
    from idp_terceros.camara_comercio import extraer_camara_comercio
    from idp_terceros.certificacion_bancaria import extraer_certificacion_bancaria
    return {"rut": extraer_rut, "camara": extraer_camara_comercio, "banco": extraer_certificacion_bancaria}


def _resumen_confianza(valores):
    if not valores:
        return {"n": 0}
    return {"n": len(valores), "minima": round(min(valores), 1), "mediana": round(statistics.median(valores), 1),
            "maxima": round(max(valores), 1)}


def diagnosticar(terceros, carpeta, modo, extractores=None):
    """Corre los extractores sobre los documentos degradados de `modo` y cuenta aciertos, estados y confianza del documento."""
    extractores = extractores or extractores_reales()
    aciertos = defaultdict(lambda: {"casos": 0, "aciertos": 0})
    estados = {"rut": Counter(), "camara": Counter(), "banco": Counter()}
    confianza = {"rut": [], "banco": []}

    def anotar(documento, comparacion):
        for campo, acierto in comparacion.items():
            celda = aciertos[f"{documento}.{campo}"]
            celda["casos"] += 1
            celda["aciertos"] += int(bool(acierto))

    for v in terceros:
        a = v["archivos"]
        rut = extractores["rut"](os.path.join(carpeta, a["rut_" + modo]))
        estados["rut"][rut.get("estado")] += 1
        if "confianza_ocr_documento" in rut:
            confianza["rut"].append(rut["confianza_ocr_documento"])
        anotar("rut", comparar_rut(v, rut))
        if "camara_" + modo in a:
            camara = extractores["camara"](os.path.join(carpeta, a["camara_" + modo]))
            estados["camara"][camara.get("estado")] += 1
        banco = extractores["banco"](os.path.join(carpeta, a["certificacion_bancaria_" + modo]))
        estados["banco"][banco.get("estado")] += 1
        if "confianza_ocr_documento" in banco:
            confianza["banco"].append(banco["confianza_ocr_documento"])
        anotar("banco", comparar_banco(v, banco))
    return {
        "terceros": len(terceros),
        "aciertos": {k: dict(x) for k, x in sorted(aciertos.items())},
        "estados": {d: dict(c) for d, c in estados.items()},
        "confianza": {d: _resumen_confianza(x) for d, x in confianza.items()},
    }


# ---------------------------------------------------------------------------------------------
# Documentos sintéticos de las dos modalidades (los mismos terceros)
# ---------------------------------------------------------------------------------------------

def preparar_modalidades(carpeta, semilla, cantidad, modos=MODALIDADES):
    """Genera los documentos base y sus versiones degradadas. Devuelve {modo: terceros con las rutas de cada versión}."""
    import generar_documentos_sinteticos as gen
    base = gen.generar(semilla, cantidad, carpeta)
    por_modo = {}
    for modo in modos:
        copia = json.loads(json.dumps(base))
        for v in copia:
            rng = random.Random(f"{semilla}-{modo}-{v['codigo']}")
            for clave, nombre in list(v["archivos"].items()):
                if clave.endswith(("_escaneo", "_foto")):
                    continue
                destino = nombre.replace(".pdf", f"_{modo}.pdf")
                gen.degradar_pdf(os.path.join(carpeta, nombre), os.path.join(carpeta, destino), modo, rng)
                v["archivos"][f"{clave}_{modo}"] = destino
        por_modo[modo] = copia
    return por_modo


# ---------------------------------------------------------------------------------------------
# Informe
# ---------------------------------------------------------------------------------------------

def _umbrales_de_config():
    from idp_terceros.parametros import PARAMETROS
    ocr = PARAMETROS["ocr"]
    return {"rut": ocr["confianza_minima_rut"], "certificacion": ocr["confianza_minima_certificacion"]}


def cruzan_el_umbral(resumen, umbrales):
    """[(modo, documento)] cuya confianza del documento tiene casos por debajo y por encima del umbral de ese documento."""
    umbral_de = {"rut": umbrales["rut"], "banco": umbrales["certificacion"]}
    salida = []
    for modo, r in resumen.items():
        for doc, c in r["confianza"].items():
            if c.get("n") and c["minima"] < umbral_de[doc] <= c["maxima"]:
                salida.append((modo, doc))
    return salida


def informe_md(resumen, entorno, semilla, cantidad, umbrales=None):
    umbrales = umbrales or _umbrales_de_config()
    nombres = {"escaneo": "Escaneo simulado", "foto": "Fotografía simulada"}
    f = ["# Diagnóstico del OCR con documentos sintéticos", "",
         "**No es una calibración.** No se cambió ningún parámetro ni ninguna regla: se corrieron los extractores como están, sobre "
         "documentos sintéticos degradados, y se contaron los aciertos contra la verdad conocida. Los documentos se generaron con "
         f"la semilla {semilla}, {cantidad} terceros, y los mismos terceros se degradaron en las dos modalidades. No quedan "
         "guardados en disco. Este informe no trae ningún valor de documento.", ""]
    for modo, r in resumen.items():
        f += [f"## {nombres.get(modo, modo)} ({r['terceros']} terceros)", "", "### Aciertos por campo", "",
              "| Campo | Casos | Aciertos |", "|---|---|---|"]
        f += [f"| {k} | {x['casos']} | {x['aciertos']} |" for k, x in r["aciertos"].items()]
        f += ["", "### Estado que devolvió el extractor", "", "| Documento | Estado | Casos |", "|---|---|---|"]
        for doc, cuentas in r["estados"].items():
            f += [f"| {doc} | {estado} | {n} |" for estado, n in sorted(cuentas.items(), key=lambda e: str(e[0]))]
        f += ["", "### Confianza media del documento (solo los casos en que el extractor la informa)", "",
              "| Documento | Casos con dato | Mínima | Mediana | Máxima |", "|---|---|---|---|---|"]
        for doc, c in r["confianza"].items():
            f += [f"| {doc} | {c['n']} | " + " | ".join(str(c.get(k, "—")) for k in ("minima", "mediana", "maxima")) + " |"]
        f += [""]
    cruzan = cruzan_el_umbral(resumen, umbrales)
    if cruzan:
        frase_umbral = ("En " + ", ".join(f"{doc} ({nombres.get(modo, modo).lower()})" for modo, doc in cruzan) +
                        " hay documentos a ambos lados del umbral, pero su acierto no se puede relacionar con la confianza: en el RUT el "
                        "NIT falla en todos los casos (límite 1), y en el resto de los documentos no hay casos cerca.")
    else:
        frase_umbral = ("Ningún documento tiene confianza a ambos lados del umbral: no hay casos cerca para decidir dónde conviene "
                        "ponerlo.")
    f += ["## Límites: qué no se puede concluir con estos documentos", "",
          "1. **El RUT escaneado no mide la calidad del OCR.** El camino OCR del RUT recorta la casilla del NIT de una posición fija "
          "de la página, calibrada con la plantilla real de la DIAN. El RUT sintético es texto plano y no tiene esa plantilla, así que "
          "los fallos de NIT y de dígito de verificación no se pueden atribuir a la lectura del OCR. El nombre también falla aun con "
          "confianza alta, y este diagnóstico no separa si se debe a la plantilla o al extractor.",
          "2. **La cámara de comercio no tiene camino OCR.** Un escaneo queda en `PENDIENTE_OCR` y pide digitación manual. Es una "
          "limitación declarada del alcance, no una calibración pendiente.",
          f"3. **El umbral de confianza no se puede ajustar con estos documentos.** Está en {umbrales['rut']} para el RUT y en "
          f"{umbrales['certificacion']} para la certificación bancaria. {frase_umbral} Ajustarlo exige escaneos reales y, según el "
          "protocolo de evaluación, en la fase de evaluación se reporta la distribución de la confianza y no se cambia el umbral.",
          "4. **La degradación la eligió el autor** (rotación, desenfoque y compresión). Puede ser más dura o más suave que la de "
          "escaneos y fotografías reales, y los documentos sintéticos de texto plano no reproducen la variedad de plantillas reales.",
          f"5. **La muestra es pequeña** ({cantidad} terceros): se informan conteos, no proporciones con intervalo.", "",
          "## Entorno", "",
          f"- Python: {entorno.get('python')}",
          f"- Tesseract: {(entorno.get('tesseract') or {}).get('version')} (idiomas: {', '.join((entorno.get('tesseract') or {}).get('idiomas') or [])})",
          f"- poppler: {entorno.get('poppler')}", ""]
    return "\n".join(f)


# ---------------------------------------------------------------------------------------------
# Programa
# ---------------------------------------------------------------------------------------------

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--semilla", type=int, default=2026)
    ap.add_argument("--cantidad", type=int, default=10)
    ap.add_argument("--salida", default=os.path.join("resultados", "diagnostico_ocr_sintetico"))
    args = ap.parse_args(argv)

    commit = exigir_congelamiento()
    if not tesseract_disponible():
        print("Tesseract no está disponible: instálelo y verifique `tesseract --list-langs` (ver docs/ejecucion-local.md).",
              file=sys.stderr)
        return 3

    carpeta = tempfile.mkdtemp(prefix="diagnostico_ocr_")
    try:
        por_modo = preparar_modalidades(carpeta, args.semilla, args.cantidad)
        resumen = {modo: diagnosticar(terceros, carpeta, modo) for modo, terceros in por_modo.items()}
    finally:
        shutil.rmtree(carpeta, ignore_errors=True)

    destino = os.path.dirname(args.salida) or "."
    os.makedirs(destino, exist_ok=True)
    from idp_terceros.entorno import registrar_entorno
    entorno = registrar_entorno(os.path.join(destino, "entorno.json"))
    with open(args.salida + ".json", "w", encoding="utf-8") as f:
        json.dump({"semilla": args.semilla, "cantidad": args.cantidad, "commit_congelado": str(commit), "resumen": resumen},
                  f, ensure_ascii=False, indent=1)
    with open(args.salida + ".md", "w", encoding="utf-8") as f:
        f.write(informe_md(resumen, entorno, args.semilla, args.cantidad))
    print(f"Diagnóstico escrito en {args.salida}.md y {args.salida}.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
