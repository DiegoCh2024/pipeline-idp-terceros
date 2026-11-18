# -*- coding: utf-8 -*-
"""
Evaluación de la extracción sobre el conjunto reservado (C1 y M3 del plan de cierre de brechas).

Calcula, por campo crítico y por estrato (tipo de documento y fuente: PDF con texto o escaneado): exactitud exacta, Precision,
Recall, F1, CER y WER, con intervalo de confianza del 95 % por bootstrap sobre los documentos (2 000 remuestreos, semilla fija)
y de Wilson para las proporciones. Compara con el criterio fijado de antemano (F1 >= 0,90 en PDF con texto) y marca cumple o no
cumple sin cambiarlo, y genera el análisis de los errores más frecuentes con su causa probable.

Antes de medir exige que el código sea el de la etiqueta `evaluacion-congelada-v2` y que ningún documento escaneado dependa de un
OCR simulado (resultados/entorno.json con la versión real de Tesseract).

Uso:
    python scripts/evaluacion/evaluar_extraccion.py verificacion.xlsx carpeta_json
        [--inventario docs/inventario.yaml] [--salida resultados/oe4_extraccion.md]
        [--sin-congelamiento]    # solo para ensayos con datos sintéticos; el informe lo declara «no es una evaluación válida»
"""
import argparse
import importlib.util
import io
import json
import os
import re
import sys
from collections import Counter, defaultdict

from rapidfuzz.distance import Levenshtein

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

UMBRAL_F1 = oe4.UMBRAL_F1_PROPUESTA          # 0,90, fijado en la propuesta inicial
FUENTE_PRINCIPAL = "nativo"                  # el resultado principal es sobre PDF con texto
REMUESTREOS = 2000
SEMILLA = 2026
UMBRAL_OCR = 60


HOJA_CASILLA_53 = "Responsabilidades_verificadas"
TIPOS_CON_PERSONAS = ("rut", "camara_comercio")


def codigos_casilla_53(texto):
    """Conjunto de códigos de la casilla 53 escritos en una celda («05, 07, 14»), con dos dígitos; el orden no importa."""
    if texto is None or not str(texto).strip():
        return set()
    salida = set()
    for t in re.split(r"[,;\s]+", str(texto).strip()):
        if not t:
            continue
        if not re.fullmatch(r"\d{1,2}", t):
            raise ValueError(f"código de la casilla 53 no válido: {t!r}")
        salida.add(t.zfill(2))
    return salida


class OcrNoReal(Exception):
    """Hay documentos escaneados y el entorno no registra un Tesseract real."""


# ---------------------------------------------------------------------------------------------
# Conteos por documento (la unidad que se remuestrea)
# ---------------------------------------------------------------------------------------------

def contar_documento(doc_id, gold, pred):
    """Conteos de un documento con las mismas reglas que oe4.evaluar_campos, más los errores campo por campo."""
    c = {"tp": 0, "fp": 0, "fn": 0, "aciertos": 0, "presentes": 0, "ed_c": 0, "len_c": 0, "ed_w": 0, "len_w": 0,
         "errores": []}
    for clave in set(gold) | set(pred):
        d, campo = clave
        if d != doc_id:
            continue
        g, p = oe4.normalizar(campo, gold.get(clave)), oe4.normalizar(campo, pred.get(clave))
        if g is None and p is None:
            continue
        if g is not None:
            c["presentes"] += 1
        if g is not None and p == g:
            c["tp"] += 1
            c["aciertos"] += 1
        elif g is None:
            c["fp"] += 1
            c["errores"].append((campo, "sobrante"))
        elif p is None:
            c["fn"] += 1
            c["errores"].append((campo, "no extraído"))
        else:
            c["fp"] += 1
            c["fn"] += 1
            c["errores"].append((campo, "valor distinto"))
        if g is not None:
            c["ed_c"] += Levenshtein.distance(g, p or "")
            c["len_c"] += len(g)
            if campo in oe4.CAMPOS_TEXTO:
                c["ed_w"] += Levenshtein.distance(g.split(), (p or "").split())
                c["len_w"] += len(g.split())
    return c


def metricas(conteos):
    """Métricas de un conjunto de documentos a partir de sus conteos."""
    tp = sum(c["tp"] for c in conteos)
    fp = sum(c["fp"] for c in conteos)
    fn = sum(c["fn"] for c in conteos)
    precision, recall, f1 = oe4._prf(tp, fp, fn)
    largo_c = sum(c["len_c"] for c in conteos)
    largo_w = sum(c["len_w"] for c in conteos)
    return {
        "documentos": len(conteos),
        "campos": sum(c["presentes"] for c in conteos),
        "aciertos": sum(c["aciertos"] for c in conteos),
        "precision": precision, "recall": recall, "f1": f1,
        "cer": sum(c["ed_c"] for c in conteos) / largo_c if largo_c else None,
        "wer": sum(c["ed_w"] for c in conteos) / largo_w if largo_w else None,
    }


def con_intervalos(conteos, remuestreos=REMUESTREOS, semilla=SEMILLA):
    """Métricas más los intervalos del 95 %: Wilson para la exactitud y bootstrap sobre los documentos para el resto."""
    m = metricas(conteos)
    m["exactitud"] = m["aciertos"] / m["campos"] if m["campos"] else None
    m["exactitud_ic"] = est.wilson(m["aciertos"], m["campos"])
    for clave in ("precision", "recall", "f1", "cer", "wer"):
        m[clave + "_ic"] = est.bootstrap(conteos, lambda muestra, k=clave: metricas(muestra)[k], remuestreos, semilla)
    return m


# ---------------------------------------------------------------------------------------------
# Análisis
# ---------------------------------------------------------------------------------------------

def estratos(documentos):
    """{(tipo_documento, fuente): [doc_id]} a partir de la hoja Documentos de la plantilla."""
    salida = defaultdict(list)
    for d in documentos:
        salida[(d["tipo_documento"], d["fuente"])].append(d["doc_id"])
    return salida


def causa_probable(tipo, fuente, emisor, emisores_de_desarrollo):
    """Clasificación automática de la causa de un error; la confirma el autor al revisar el informe."""
    if fuente == "escaneado":
        return "OCR"
    if emisor and emisor not in emisores_de_desarrollo.get(tipo, set()):
        return "plantilla nueva"
    return "regla"


def plantilla_en_kit(d, emisores_de_desarrollo):
    """«si» o «no» según la plantilla de un certificado o una certificación (fila del inventario) esté representada en el kit
    con que se desarrolló el prototipo; None para el RUT, que tiene un solo formato. Manda el campo `plantilla_en_kit` que
    anota el autor; sin él, se deriva del emisor: uno que no figura entre los documentos de desarrollo es una plantilla nueva."""
    if d.get("tipo") not in ("cc", "cb"):
        return None
    valor = d.get("plantilla_en_kit")
    if valor in (True, False):        # YAML 1.1 lee «si» y «no» sin comillas como booleanos
        valor = "si" if valor else "no"
    if valor in ("si", "no"):
        return valor
    return "si" if d.get("emisor") in emisores_de_desarrollo.get(d["tipo"], set()) else "no"


def analizar(documentos, gold, pred, inventario=None, remuestreos=REMUESTREOS, semilla=SEMILLA):
    """Resultado completo de la evaluación (diccionario listo para el informe)."""
    por_doc = {d["doc_id"]: contar_documento(d["doc_id"], gold, pred) for d in documentos}
    info_doc = {d["doc_id"]: d for d in documentos}
    resultado = {"por_estrato": {}, "por_campo": {}, "errores": [], "global_por_fuente": {}}

    for (tipo, fuente), ids in sorted(estratos(documentos).items()):
        conteos = [por_doc[i] for i in ids]
        m = con_intervalos(conteos, remuestreos, semilla)
        m["cumple"] = None if fuente != FUENTE_PRINCIPAL or m["f1"] is None else m["f1"] >= UMBRAL_F1
        # El criterio cae dentro del intervalo: con estos documentos no se puede afirmar ni que cumple ni que no.
        m["ic_incluye_criterio"] = (None if m["f1_ic"][0] is None or m["cumple"] is None
                                    else m["f1_ic"][0] < UMBRAL_F1 <= m["f1_ic"][1])
        resultado["por_estrato"][(tipo, fuente)] = m

    for fuente in sorted({d["fuente"] for d in documentos}):
        conteos = [por_doc[d["doc_id"]] for d in documentos if d["fuente"] == fuente]
        m = con_intervalos(conteos, remuestreos, semilla)
        m["cumple"] = None if fuente != FUENTE_PRINCIPAL or m["f1"] is None else m["f1"] >= UMBRAL_F1
        resultado["global_por_fuente"][fuente] = m

    # Por campo dentro de cada tipo de documento y fuente (sin intervalo: n por campo es pequeño)
    for (tipo, fuente), ids in sorted(estratos(documentos).items()):
        sub_gold = {k: v for k, v in gold.items() if k[0] in ids}
        sub_pred = {k: v for k, v in pred.items() if k[0] in ids}
        por_campo, _, _, _ = oe4.evaluar_campos(sub_gold, sub_pred)
        resultado["por_campo"][(tipo, fuente)] = {
            c: v for c, v in por_campo.items() if c in oe4.CAMPOS_CRITICOS.get(tipo, [])}

    emisores_dev = defaultdict(set)
    emisor_de = {}
    filas_inv = (inventario or {}).get("documentos", []) or []
    for d in filas_inv:
        emisor_de[d["id"]] = (d.get("emisor"), d.get("tipo"))
        if d.get("conjunto") == "desarrollo" and d.get("emisor"):
            emisores_dev[d["tipo"]].add(d["emisor"])
    # N-14: plantilla representada o no en el kit, para certificados y certificaciones del inventario
    plantilla = {d["id"]: plantilla_en_kit(d, emisores_dev) for d in filas_inv if d.get("conjunto") != "desarrollo"}
    resultado["por_plantilla"] = {}
    for valor in ("si", "no"):
        ids = [i for i in por_doc if plantilla.get(i) == valor]
        if ids:
            resultado["por_plantilla"][valor] = con_intervalos([por_doc[i] for i in ids], remuestreos, semilla)
    tipo_inv = {"rut": "rut", "camara_comercio": "cc", "certificacion_bancaria": "cb"}
    causas = Counter()
    for doc_id, c in por_doc.items():
        d = info_doc[doc_id]
        emisor, _ = emisor_de.get(doc_id, (None, None))
        causa = causa_probable(tipo_inv[d["tipo_documento"]], d["fuente"], emisor, emisores_dev)
        if causa != "OCR" and plantilla.get(doc_id) is not None:
            causa = "plantilla nueva" if plantilla[doc_id] == "no" else "regla"
        for campo, clase in c["errores"]:
            causas[(d["tipo_documento"], campo, clase, d["fuente"], causa)] += 1
    resultado["errores"] = causas.most_common(10)
    resultado["total_errores"] = sum(causas.values())
    return resultado


def evaluar_lista(documentos, gold, pred, remuestreos=REMUESTREOS, semilla=SEMILLA):
    """Campos de lista evaluados como conjuntos, por tipo de documento y fuente.

    gold y pred: {doc_id: conjunto}. Un documento sin verdad (no está en gold) no entra; uno con la verdad y lo extraído vacíos
    tampoco (no aplica). Elemento de la verdad que se extrajo: verdadero positivo; que no se extrajo: falso negativo; extraído
    que no está en la verdad: falso positivo. El orden no importa. Precision, Recall y F1 sobre las sumas (micro), con el
    intervalo del F1 por bootstrap sobre los documentos."""
    por = defaultdict(list)
    for d in documentos:
        i = d["doc_id"]
        if i not in gold:
            continue
        g, p = gold[i], pred.get(i, set())
        if not g and not p:
            continue
        por[(d["tipo_documento"], d["fuente"])].append({"tp": len(g & p), "fp": len(p - g), "fn": len(g - p)})

    def _f1(muestra):
        return oe4._prf(*(sum(c[k] for c in muestra) for k in ("tp", "fp", "fn")))[2]

    salida = {}
    for clave, conteos in sorted(por.items()):
        tp, fp, fn = (sum(c[k] for c in conteos) for k in ("tp", "fp", "fn"))
        precision, recall, f1 = oe4._prf(tp, fp, fn)
        salida[clave] = {"documentos": len(conteos), "esperados": tp + fn, "extraidos": tp + fp, "aciertos": tp,
                         "precision": precision, "recall": recall, "f1": f1,
                         "f1_ic": est.bootstrap(conteos, _f1, remuestreos, semilla)}
    return salida


def verdad_de_listas(datos, filas_53):
    """Verdad de las personas (por número de identificación, solo dígitos) y de la casilla 53 (None si la hoja no existe)."""
    tipos = {d["doc_id"]: d["tipo_documento"] for d in datos["Documentos"]}
    personas = {i: set() for i, t in tipos.items() if t in TIPOS_CON_PERSONAS}
    for f in datos.get("Personas_verificadas", []):
        i = f.get("doc_id")
        n = oe4.normalizar("nit", f.get("numero_identificacion"))
        if i in personas and n:
            personas[i].add(n)
    casilla = None
    if filas_53 is not None:
        casilla = {}
        for f in filas_53:
            estado = str(f.get("estado") or "").strip().lower()
            if tipos.get(f.get("doc_id")) == "rut" and estado in ("verificado", "ausente"):
                casilla[f["doc_id"]] = codigos_casilla_53(f.get("codigos")) if estado == "verificado" else set()
    return personas, casilla


def casilla_53_extraida(carpeta_json, documentos):
    salida = {}
    for d in documentos:
        ruta = os.path.join(carpeta_json, f"{d['doc_id']}.json")
        if d["tipo_documento"] == "rut" and os.path.exists(ruta):
            with io.open(ruta, encoding="utf-8") as f:
                r = json.load(f)
            salida[d["doc_id"]] = {str(x.get("codigo")).zfill(2) for x in (r.get("responsabilidades") or [])
                                   if x.get("codigo") is not None}
    return salida


def leer_casilla_53(ruta_verificacion):
    """Filas de la hoja de la casilla 53, o None si la plantilla no la tiene (plantillas anteriores al borrador 41)."""
    from openpyxl import load_workbook
    wb = load_workbook(ruta_verificacion, data_only=True)
    return oe4.leer_hoja(wb, HOJA_CASILLA_53) if HOJA_CASILLA_53 in wb.sheetnames else None


def distribucion_confianza_ocr(carpeta_json, documentos):
    """Confianza media del OCR de los documentos escaneados (descriptiva; el umbral de 60 no se cambia en esta fase)."""
    valores = []
    for d in documentos:
        if d["fuente"] != "escaneado":
            continue
        ruta = os.path.join(carpeta_json, f"{d['doc_id']}.json")
        if os.path.exists(ruta):
            with io.open(ruta, encoding="utf-8") as f:
                v = json.load(f).get("confianza_ocr_documento")
            if isinstance(v, (int, float)):
                valores.append(float(v))
    if not valores:
        return None
    r = est.resumen_numerico(valores)
    r["bajo_el_umbral"] = sum(1 for v in valores if v < UMBRAL_OCR)
    r["umbral"] = UMBRAL_OCR
    return r


def exigir_ocr_real(carpeta_json, documentos):
    """Falla si hay escaneados y resultados/entorno.json no registra Tesseract: sería un resultado con OCR simulado."""
    if not any(d["fuente"] == "escaneado" for d in documentos):
        return None
    ruta = os.path.join(carpeta_json, "entorno.json")
    if not os.path.exists(ruta):
        raise OcrNoReal("Hay documentos escaneados y no existe entorno.json junto a las salidas: no se sabe con qué OCR se obtuvieron.")
    with io.open(ruta, encoding="utf-8") as f:
        entorno = json.load(f)
    version = (entorno.get("tesseract") or {}).get("version")
    if not version:
        raise OcrNoReal("entorno.json no registra la versión de Tesseract: el OCR de los escaneados no fue real.")
    return entorno


# ---------------------------------------------------------------------------------------------
# Informe
# ---------------------------------------------------------------------------------------------

def _p(x, dec=3):
    return "—" if x is None else f"{x:.{dec}f}".replace(".", ",")


def _ic(par, dec=3):
    return "—" if par is None or par[0] is None else f"{_p(par[0], dec)} a {_p(par[1], dec)}"


def _cumple(valor):
    return {True: "cumple", False: "no cumple", None: "sin criterio"}[valor]


def informe_md(resultado, entorno=None, confianza_ocr=None, valido=True, parametros=None):
    nombre = {"rut": "RUT", "camara_comercio": "Certificado de cámara", "certificacion_bancaria": "Certificación bancaria"}
    fuente = {"nativo": "PDF con texto", "escaneado": "Escaneado"}
    salida = ["# Evaluación de la extracción (OE4)", ""]
    if not valido:
        salida += ["> **No es una evaluación válida:** se corrió sin la etiqueta `evaluacion-congelada-v2`. Sirve para ensayar la "
                   "herramienta con datos sintéticos.", ""]
    salida += [f"Criterio fijado de antemano: F1 de {_p(UMBRAL_F1, 2)} o más en PDF con texto. Intervalos del 95 % por bootstrap sobre "
               f"los documentos ({REMUESTREOS} remuestreos, semilla {SEMILLA}) y de Wilson para la exactitud.", "",
               "El F1 de cada estrato y el global son micro: suman los verdaderos positivos, los falsos positivos y los falsos "
               "negativos de todos los campos simples y calculan Precision, Recall y F1 sobre esas sumas. Un valor correcto es un "
               "verdadero positivo; un valor distinto, un falso positivo y un falso negativo; un campo que el documento trae y no "
               "se extrajo, un falso negativo; uno extraído que el documento no trae, un falso positivo; y un campo vacío en la "
               "verdad y en lo extraído no cuenta.", ""]
    if entorno:
        salida += [f"Entorno: Python {entorno.get('python')}, Tesseract {(entorno.get('tesseract') or {}).get('version')}, "
                   f"idiomas {', '.join((entorno.get('tesseract') or {}).get('idiomas') or [])}.", ""]
    if parametros:
        salida += [f"Parámetros: hash `{parametros.get('hash')}`.", ""]
    salida += ["## Por estrato", "",
               "| Documento | Fuente | Documentos | Campos | Exactitud (IC) | Precision | Recall | F1 (IC) | CER (IC) | WER (IC) | Criterio |",
               "|---|---|---|---|---|---|---|---|---|---|---|"]
    for (tipo, f), m in resultado["por_estrato"].items():
        aviso = " (el intervalo incluye el criterio)" if m.get("ic_incluye_criterio") else ""
        salida.append(f"| {nombre[tipo]} | {fuente[f]} | {m['documentos']} | {m['campos']} | {_p(m['exactitud'])} ({_ic(m['exactitud_ic'])}) | "
                      f"{_p(m['precision'])} | {_p(m['recall'])} | {_p(m['f1'])} ({_ic(m['f1_ic'])}) | {_p(m['cer'])} ({_ic(m['cer_ic'])}) | "
                      f"{_p(m['wer'])} ({_ic(m['wer_ic'])}) | {_cumple(m['cumple'])}{aviso} |")
    salida += ["", "## Global por fuente", "",
               "| Fuente | Documentos | Campos | F1 (IC) | CER (IC) | Criterio |", "|---|---|---|---|---|---|"]
    for f, m in resultado["global_por_fuente"].items():
        salida.append(f"| {fuente[f]} | {m['documentos']} | {m['campos']} | {_p(m['f1'])} ({_ic(m['f1_ic'])}) | "
                      f"{_p(m['cer'])} ({_ic(m['cer_ic'])}) | {_cumple(m['cumple'])} |")
    por_plantilla = resultado.get("por_plantilla") or {}
    if por_plantilla:
        salida += ["", "## Según la plantilla (Tabla G4)", "",
                   "Certificados de cámara y certificaciones bancarias, según su plantilla esté representada en el kit con que se "
                   "desarrolló el prototipo (campo `plantilla_en_kit` del inventario o, si falta, emisor presente entre los "
                   "documentos de desarrollo).", "",
                   "| Plantilla | Documentos | Campos | F1 (IC) | CER (IC) |", "|---|---|---|---|---|"]
        for valor, etiqueta in (("si", "Plantilla del kit"), ("no", "Plantilla nueva")):
            m = por_plantilla.get(valor)
            if m:
                salida.append(f"| {etiqueta} | {m['documentos']} | {m['campos']} | {_p(m['f1'])} ({_ic(m['f1_ic'])}) | "
                              f"{_p(m['cer'])} ({_ic(m['cer_ic'])}) |")
    salida += ["", "## Por campo crítico", "",
               "Sin intervalo: con tan pocos documentos por campo un intervalo diría más de lo que los datos sostienen.", ""]
    for (tipo, f), campos in resultado["por_campo"].items():
        salida += [f"### {nombre[tipo]}, {fuente[f].lower()}", "", "| Campo | Aciertos | Falsos positivos | Falsos negativos | Precision | Recall | F1 |",
                   "|---|---|---|---|---|---|---|"]
        for campo, v in campos.items():
            salida.append(f"| {campo} | {v['tp']} | {v['fp']} | {v['fn']} | {_p(v['precision'])} | {_p(v['recall'])} | {_p(v['f1'])} |")
        salida.append("")
    listas = resultado.get("listas")
    if listas is not None:
        salida += ["## Campos de lista", "",
                   "Se evalúan como conjuntos: el orden no importa; un elemento de la verdad que no se extrajo es un falso negativo, "
                   "uno extraído que no está en la verdad es un falso positivo, y una identificación o un código distinto cuenta como "
                   "ambos. Las personas se emparejan por número de identificación (solo dígitos); el nombre no entra en esta medida. "
                   "Un documento sin elementos en la verdad ni en lo extraído no cuenta. Estas listas no entran en el F1 global.", "",
                   "| Lista | Documento | Fuente | Documentos | Esperados | Extraídos | Aciertos | Precision | Recall | F1 (IC) |",
                   "|---|---|---|---|---|---|---|---|---|---|"]
        for lista, por in listas.items():
            if por is None:
                salida.append(f"| {lista} | — | — | — | — | — | — | — | — | sin la hoja {HOJA_CASILLA_53}: no se evaluó |")
                continue
            for (tipo, f), m in por.items():
                salida.append(f"| {lista} | {nombre[tipo]} | {fuente[f]} | {m['documentos']} | {m['esperados']} | "
                              f"{m['extraidos']} | {m['aciertos']} | {_p(m['precision'])} | {_p(m['recall'])} | "
                              f"{_p(m['f1'])} ({_ic(m['f1_ic'])}) |")
        salida.append("")
    salida += ["## Errores más frecuentes", "",
               f"Total de errores: {resultado['total_errores']}. La causa es una clasificación automática (escaneado → OCR; plantilla que "
               "no está en el kit, según el campo `plantilla_en_kit` o, si falta, el emisor → plantilla nueva; el resto → regla) que el autor confirma al revisarla.", "",
               "| # | Documento | Campo | Clase de error | Fuente | Causa probable | Veces |", "|---|---|---|---|---|---|---|"]
    for i, ((tipo, campo, clase, f, causa), veces) in enumerate(resultado["errores"], 1):
        salida.append(f"| {i} | {nombre[tipo]} | {campo} | {clase} | {fuente[f]} | {causa} | {veces} |")
    if confianza_ocr:
        salida += ["", "## Confianza del OCR en los escaneados reservados", "",
                   f"{confianza_ocr['n']} documentos: mediana {_p(confianza_ocr['mediana'], 1)}, mínimo {_p(confianza_ocr['minimo'], 1)}, "
                   f"máximo {_p(confianza_ocr['maximo'], 1)}. {confianza_ocr['bajo_el_umbral']} quedan por debajo del umbral de "
                   f"{confianza_ocr['umbral']}. Es una descripción: el umbral no se cambia en esta fase."]
    salida += ["", "## Notas", "",
               "- La unidad que se remuestrea es el documento, no el campo: los campos de un mismo documento no son independientes.",
               "- Un intervalo ancho es un resultado: con n pequeño no se puede afirmar más de lo que dice el intervalo.",
               "- Los casos que antes se probaron con OCR simulado se marcan aparte en el informe final."]
    return "\n".join(salida) + "\n"


# ---------------------------------------------------------------------------------------------
# Línea de comandos
# ---------------------------------------------------------------------------------------------

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("verificacion")
    parser.add_argument("carpeta_json")
    parser.add_argument("--inventario", default=os.path.join(RAIZ, "docs", "inventario.yaml"))
    parser.add_argument("--salida", default=os.path.join(RAIZ, "resultados", "oe4_extraccion.md"))
    parser.add_argument("--sin-congelamiento", action="store_true")
    args = parser.parse_args(argv)

    valido = not args.sin_congelamiento
    if valido:
        verificar_congelamiento.exigir()
    datos = oe4.cargar_verificacion(args.verificacion)
    documentos = datos["Documentos"]
    try:
        entorno = exigir_ocr_real(args.carpeta_json, documentos)
    except OcrNoReal as e:
        print("EVALUACIÓN BLOQUEADA: " + str(e), file=sys.stderr)
        return 3
    gold = {(f["doc_id"], f["campo"]): f["valor_verificado"] for f in datos["Campos_verificados"] if f.get("campo")}
    pred, personas_pred = oe4.predicciones_desde_json(args.carpeta_json, documentos)
    inventario = None
    if args.inventario and os.path.exists(args.inventario):
        import yaml
        with io.open(args.inventario, encoding="utf-8") as f:
            inventario = yaml.safe_load(f)
    resultado = analizar(documentos, gold, pred, inventario)
    verdad_personas, verdad_53 = verdad_de_listas(datos, leer_casilla_53(args.verificacion))
    resultado["listas"] = {
        "Representantes y socios": evaluar_lista(documentos, verdad_personas, personas_pred),
        "Casilla 53 del RUT": (None if verdad_53 is None else
                               evaluar_lista(documentos, verdad_53, casilla_53_extraida(args.carpeta_json, documentos))),
    }
    primero = next((os.path.join(args.carpeta_json, n) for n in sorted(os.listdir(args.carpeta_json)) if n.endswith(".json")
                    and n != "entorno.json"), None)
    parametros = None
    if primero:
        with io.open(primero, encoding="utf-8") as f:
            parametros = json.load(f).get("parametros")
    texto = informe_md(resultado, entorno, distribucion_confianza_ocr(args.carpeta_json, documentos), valido, parametros)
    os.makedirs(os.path.dirname(os.path.abspath(args.salida)), exist_ok=True)
    io.open(args.salida, "w", encoding="utf-8", newline="\n").write(texto)
    print(f"Informe escrito en {args.salida}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
