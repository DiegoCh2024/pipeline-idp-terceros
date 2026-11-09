# -*- coding: utf-8 -*-
"""
Evaluación del OE4: calidad de la extracción (Precision, Recall, F1, CER, WER), captura de
representantes y socios, tiempos por trámite y facilidad de uso (escala SUS).

La comparación es PAREADA: los mismos documentos se miden por la vía manual (lo que digitó una
persona) y por la vía del prototipo, contra los valores verificados a mano contra el documento.

Uso:
    python scripts/evaluar_oe4.py plantilla  verificacion.xlsx
    python scripts/evaluar_oe4.py extraer    verificacion.xlsx carpeta_pdfs carpeta_json
    python scripts/evaluar_oe4.py evaluar    verificacion.xlsx carpeta_json resultados.xlsx

Los PDF reales y los datos reales nunca se versionan (.gitignore); trabajar con documentos
anonimizados o con códigos (D001, D002...) y no con NIT ni nombres.
"""
import io
import json
import os
import re
import statistics
import sys
import unicodedata

from rapidfuzz.distance import Levenshtein

# Campos críticos por tipo de documento: nombre tal como los devuelve el extractor (`campos`).
CAMPOS_CRITICOS = {
    "rut": ["nit", "dv", "razon_social", "nombre_completo", "direccion_principal", "ciudad",
            "correo_electronico", "telefono_1", "actividad_principal_codigo", "fecha_generacion_documento"],
    "camara_comercio": ["nit", "razon_social", "camara_comercio_emisora", "matricula_no", "fecha_expedicion",
                        "ultimo_ano_renovado", "ciiu_principal"],
    "certificacion_bancaria": ["banco", "nombre_titular", "numero_identificacion_titular", "tipo_cuenta",
                               "numero_cuenta", "fecha_expedicion"],
}
CAMPOS_DIGITOS = {"nit", "dv", "telefono_1", "actividad_principal_codigo", "matricula_no", "ultimo_ano_renovado",
                  "ciiu_principal", "numero_identificacion_titular", "numero_cuenta"}
CAMPOS_TEXTO = {"razon_social", "nombre_completo", "nombre_titular", "banco", "ciudad", "direccion_principal",
                "camara_comercio_emisora", "tipo_cuenta"}
UMBRAL_F1_PROPUESTA = 0.90   # resultado esperado de la propuesta de Proyecto de Grado I
UMBRAL_SUS = 68              # promedio de referencia de la escala SUS


# ------------------------------------------------------------------ normalización y métricas
def _sin_tildes(texto):
    return "".join(c for c in unicodedata.normalize("NFD", texto) if unicodedata.category(c) != "Mn")


def normalizar(campo, valor):
    """Valor comparable, o None si está vacío. 'S.A.S.' y 'SAS' deben coincidir; el NIT solo cuenta dígitos."""
    if valor is None:
        return None
    texto = str(valor).strip()
    if not texto:
        return None
    if campo in CAMPOS_DIGITOS:
        return re.sub(r"\D", "", texto) or None
    if campo == "correo_electronico":
        return texto.lower()
    if campo.startswith("fecha"):
        return re.sub(r"[/.]", "-", texto)
    texto = _sin_tildes(texto).upper()
    texto = re.sub(r"[^A-Z0-9 ]", "", texto)
    return " ".join(texto.split()) or None


def _prf(tp, fp, fn):
    precision = tp / (tp + fp) if (tp + fp) else None
    recall = tp / (tp + fn) if (tp + fn) else None
    f1 = (2 * precision * recall / (precision + recall)) if precision and recall else (0.0 if (precision is not None and recall is not None) else None)
    return precision, recall, f1


def evaluar_campos(gold, pred):
    """
    gold y pred: {(doc_id, campo): valor}. Un valor correcto es TP; uno distinto cuenta como FP y FN;
    un campo que existe en el documento y no se extrajo es FN; uno extraído que no existe es FP.
    Devuelve (por_campo, global, cer, wer): CER sobre todos los campos y WER solo sobre los de texto.
    """
    conteo = {}
    ediciones_c = largo_c = ediciones_w = largo_w = 0
    for clave in set(gold) | set(pred):
        _, campo = clave
        g, p = normalizar(campo, gold.get(clave)), normalizar(campo, pred.get(clave))
        c = conteo.setdefault(campo, {"tp": 0, "fp": 0, "fn": 0})
        if g is None and p is None:
            continue
        if g is not None and p == g:
            c["tp"] += 1
        elif g is None:
            c["fp"] += 1
        elif p is None:
            c["fn"] += 1
        else:
            c["fp"] += 1
            c["fn"] += 1
        if g is not None:
            ediciones_c += Levenshtein.distance(g, p or "")
            largo_c += len(g)
            if campo in CAMPOS_TEXTO:
                ediciones_w += Levenshtein.distance(g.split(), (p or "").split())
                largo_w += len(g.split())
    por_campo = {}
    for campo, c in sorted(conteo.items()):
        pr, rc, f1 = _prf(c["tp"], c["fp"], c["fn"])
        por_campo[campo] = {**c, "precision": pr, "recall": rc, "f1": f1}
    tp, fp, fn = (sum(c[k] for c in conteo.values()) for k in ("tp", "fp", "fn"))
    pr, rc, f1 = _prf(tp, fp, fn)
    global_ = {"tp": tp, "fp": fp, "fn": fn, "precision": pr, "recall": rc, "f1": f1}
    cer = ediciones_c / largo_c if largo_c else None
    wer = ediciones_w / largo_w if largo_w else None
    return por_campo, global_, cer, wer


def evaluar_personas(gold, pred):
    """gold y pred: {doc_id: conjunto de números de identificación}. Recall = capturadas / las del documento."""
    capturadas = esperadas = extraidas = 0
    for doc in set(gold) | set(pred):
        g = {normalizar("nit", x) for x in gold.get(doc, set())} - {None}
        p = {normalizar("nit", x) for x in pred.get(doc, set())} - {None}
        capturadas += len(g & p)
        esperadas += len(g)
        extraidas += len(p)
    return {
        "esperadas": esperadas, "capturadas": capturadas, "extraidas": extraidas,
        "recall": capturadas / esperadas if esperadas else None,
        "precision": capturadas / extraidas if extraidas else None,
    }


def resumen_tiempos(filas):
    """filas: dicts con tramite_id, via ('manual' o 'asistida') y minutos. Incluye la diferencia pareada."""
    por_via = {}
    for f in filas:
        por_via.setdefault(f["via"], {})[f["tramite_id"]] = float(f["minutos"])
    resumen = {}
    for via, datos in por_via.items():
        v = list(datos.values())
        resumen[via] = {"n": len(v), "mediana": statistics.median(v), "minimo": min(v), "maximo": max(v)}
    if "manual" in por_via and "asistida" in por_via:
        comunes = set(por_via["manual"]) & set(por_via["asistida"])
        if comunes:
            difs = [por_via["manual"][t] - por_via["asistida"][t] for t in comunes]
            resumen["diferencia_pareada"] = {"n": len(difs), "mediana_minutos_ahorrados": statistics.median(difs)}
    return resumen


def puntaje_sus(respuestas):
    """Escala SUS: 10 ítems de 1 a 5; los impares suman (x-1), los pares (5-x); total x 2,5 (0 a 100)."""
    if len(respuestas) != 10:
        raise ValueError("La escala SUS tiene exactamente 10 respuestas.")
    total = sum((x - 1) if i % 2 == 0 else (5 - x) for i, x in enumerate(respuestas))
    return total * 2.5


# ------------------------------------------------------------------ Excel
HOJAS = {
    "Documentos": ["doc_id", "tipo_documento", "tipo_persona", "fuente", "observaciones"],
    "Campos_verificados": ["doc_id", "campo", "valor_verificado", "estado"],
    "Digitacion_manual": ["doc_id", "campo", "valor_digitado"],
    "Personas_verificadas": ["doc_id", "numero_identificacion", "rol"],
    "Personas_manual": ["doc_id", "numero_identificacion"],
    "Tiempos": ["tramite_id", "via", "minutos", "flujo", "tipo_persona", "observaciones", "orden"],
    "SUS": ["respondiente", "rol"] + [f"p{i}" for i in range(1, 11)] + ["prefiere_cargar_archivos"],
    "Parametros": ["parametro", "valor"],
}


def crear_plantilla(ruta):
    from openpyxl import Workbook
    from openpyxl.worksheet.datavalidation import DataValidation

    wb = Workbook()
    ws = wb.active
    ws.title = "Instrucciones"
    for fila in (
        ["Plantilla de verificación del OE4"],
        ["1. Use códigos (D001, D002...) en doc_id; NUNCA NIT, cédulas ni nombres reales. El archivo mapa código -> PDF se guarda aparte."],
        ["2. Documentos: una fila por documento (tipo_documento: rut, camara_comercio o certificacion_bancaria; fuente: nativo o escaneado)."],
        ["3. Campos_verificados: el valor CORRECTO de cada campo crítico, leído del documento por una persona. Deje vacío un campo que el documento no trae."],
        ["4. Digitacion_manual y Personas_manual (opcional): lo que se digitó en el sistema actual para esos mismos documentos; permite comparar manual vs. prototipo."],
        ["5. Personas_verificadas: números de identificación de TODOS los representantes y socios que trae el documento."],
        ["6. Tiempos: minutos cronometrados por trámite, vía manual y vía asistida (use el mismo tramite_id en ambas para la comparación pareada). La columna orden dice si esa vía se hizo primero (1) o segundo (2): conviene alternarla para que el aprendizaje no favorezca siempre a la segunda."],
        ["7. SUS: 10 respuestas de 1 (totalmente en desacuerdo) a 5 (totalmente de acuerdo), en el orden estándar de la escala."],
        ["8. Parametros: fecha_referencia (AAAA-MM-DD) es la fecha contra la que se evalúa la vigencia de los documentos; sin ella la extracción no corre, para que el resultado no dependa del día de ejecución."],
        ["9. Campos_verificados, columna estado: pendiente (aún sin transcribir), verificado (el valor está en valor_verificado) o ausente (el documento no trae el campo y valor_verificado queda vacío). `python scripts/evaluacion/validar_verificacion.py` revisa que no quede ninguno pendiente."],
        [],
        ["Campos críticos por tipo de documento:"],
    ):
        ws.append(fila)
    for tipo, campos in CAMPOS_CRITICOS.items():
        ws.append([tipo, ", ".join(campos)])
    ws.column_dimensions["A"].width = 120
    for nombre, columnas in HOJAS.items():
        hoja = wb.create_sheet(nombre)
        hoja.append(columnas)
        if nombre == "Parametros":
            hoja.append(["fecha_referencia", None])
        for i, _ in enumerate(columnas, 1):
            hoja.column_dimensions[chr(64 + i)].width = 24
    validaciones = (
        ("Documentos", "B", '"rut,camara_comercio,certificacion_bancaria"'),
        ("Documentos", "D", '"nativo,escaneado"'),
        ("Tiempos", "B", '"manual,asistida"'),
    )
    for hoja, col, lista in validaciones:
        dv = DataValidation(type="list", formula1=lista, allow_blank=True)
        wb[hoja].add_data_validation(dv)
        dv.add(f"{col}2:{col}500")
    wb.save(ruta)


def leer_hoja(wb, nombre):
    if nombre not in wb.sheetnames:
        return []
    filas = list(wb[nombre].iter_rows(values_only=True))
    if not filas:
        return []
    cabecera = [str(c) for c in filas[0]]
    return [dict(zip(cabecera, f)) for f in filas[1:] if any(c is not None for c in f)]


def cargar_verificacion(ruta):
    from openpyxl import load_workbook
    wb = load_workbook(ruta, data_only=True)
    return {nombre: leer_hoja(wb, nombre) for nombre in HOJAS}


def fecha_referencia_de(datos):
    """Fecha de referencia de la hoja Parametros (None si no está diligenciada).

    Admite una fecha de Excel, AAAA-MM-DD o DD-MM-AAAA. Un valor ilegible falla con claridad en vez de caer al reloj."""
    from datetime import date, datetime
    for fila in datos.get("Parametros", []):
        if str(fila.get("parametro", "")).strip() != "fecha_referencia":
            continue
        valor = fila.get("valor")
        if valor is None or str(valor).strip() == "":
            return None
        if isinstance(valor, datetime):
            return valor
        if isinstance(valor, date):
            return datetime(valor.year, valor.month, valor.day)
        texto = str(valor).strip()
        for formato in ("%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y"):
            try:
                return datetime.strptime(texto, formato)
            except ValueError:
                continue
        raise ValueError(f"fecha_referencia ilegible en la hoja Parametros: {texto!r} (use AAAA-MM-DD)")
    return None


def _par(filas, col_valor):
    return {(f["doc_id"], f["campo"]): f[col_valor] for f in filas if f.get("campo")}


def _personas(filas):
    salida = {}
    for f in filas:
        if f.get("numero_identificacion") is not None:
            salida.setdefault(f["doc_id"], set()).add(str(f["numero_identificacion"]))
    return salida


def personas_de_resultado(resultado):
    ids = set()
    for clave in ("representantes", "socios"):
        for p in resultado.get(clave) or []:
            if p.get("numero_identificacion"):
                ids.add(str(p["numero_identificacion"]))
            elif p.get("identificacion_raw"):
                # Socios del RUT (hoja 4): número y, si es un NIT (código 31), el DV pegado al final. La verdad lleva el número
                # sin el DV. Excepción a la regla 3 de CLAUDE.md autorizada por el autor el 8 nov 2026: herramienta de
                # evaluación, no el prototipo congelado.
                digitos = re.sub(r"\D", "", str(p["identificacion_raw"]))
                if str(p.get("tipo_documento_codigo")) == "31" and len(digitos) == 10:
                    digitos = digitos[:-1]
                if digitos:
                    ids.add(digitos)
    return ids


def predicciones_desde_json(carpeta, documentos):
    campos, personas = {}, {}
    for d in documentos:
        ruta = os.path.join(carpeta, f"{d['doc_id']}.json")
        if not os.path.exists(ruta):
            continue
        resultado = json.load(io.open(ruta, encoding="utf-8"))
        for nombre, info in (resultado.get("campos") or {}).items():
            if nombre in CAMPOS_CRITICOS.get(d["tipo_documento"], []):
                campos[(d["doc_id"], nombre)] = (info or {}).get("valor")
        personas[d["doc_id"]] = personas_de_resultado(resultado)
    return campos, personas


def extraer_pdfs(documentos, carpeta_pdfs, carpeta_json, fecha_referencia):
    """Corre el extractor real sobre <carpeta_pdfs>/<doc_id>.pdf y guarda <carpeta_json>/<doc_id>.json.

    La vigencia se evalúa contra fecha_referencia (hoja Parametros del archivo de verificación), no contra el reloj."""
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
    from idp_terceros.camara_comercio import extraer_camara_comercio
    from idp_terceros.certificacion_bancaria import extraer_certificacion_bancaria
    from idp_terceros.parametros import PARAMETROS_ORIGEN
    from idp_terceros.rut import extraer_rut
    extractores = {"rut": extraer_rut, "camara_comercio": extraer_camara_comercio,
                   "certificacion_bancaria": extraer_certificacion_bancaria}
    os.makedirs(carpeta_json, exist_ok=True)
    for d in documentos:
        pdf = os.path.join(carpeta_pdfs, f"{d['doc_id']}.pdf")
        if not os.path.exists(pdf):
            print(f"  sin PDF para {d['doc_id']}")
            continue
        resultado = extractores[d["tipo_documento"]](pdf, fecha_referencia=fecha_referencia)
        resultado.pop("archivo", None)
        resultado["fecha_referencia"] = fecha_referencia.isoformat()
        resultado["parametros"] = dict(PARAMETROS_ORIGEN)  # con qué configuración se obtuvo (T9)
        io.open(os.path.join(carpeta_json, f"{d['doc_id']}.json"), "w", encoding="utf-8").write(
            json.dumps(resultado, ensure_ascii=False, default=str, indent=1))


def evaluar(datos, carpeta_json):
    documentos = datos["Documentos"]
    gold = _par(datos["Campos_verificados"], "valor_verificado")
    pred, personas_pred = predicciones_desde_json(carpeta_json, documentos)
    # solo se evalúan los documentos que el prototipo realmente procesó
    procesados = {d for d, _ in pred} | set(personas_pred)
    gold = {k: v for k, v in gold.items() if k[0] in procesados}
    resultado = {"prototipo": evaluar_campos(gold, pred)}
    manual = _par(datos["Digitacion_manual"], "valor_digitado")
    if manual:
        resultado["manual"] = evaluar_campos(gold, {k: v for k, v in manual.items() if k[0] in procesados})
    gold_personas = {d: v for d, v in _personas(datos["Personas_verificadas"]).items() if d in procesados}
    personas = {"prototipo": evaluar_personas(gold_personas, personas_pred)}
    if datos["Personas_manual"]:
        personas["manual"] = evaluar_personas(gold_personas, _personas(datos["Personas_manual"]))
    sus = []
    for r in datos["SUS"]:
        sus.append({"respondiente": r["respondiente"], "rol": r.get("rol"),
                    "puntaje": puntaje_sus([int(r[f"p{i}"]) for i in range(1, 11)]),
                    "prefiere_cargar_archivos": r.get("prefiere_cargar_archivos")})
    return {"campos": resultado, "personas": personas, "tiempos": resumen_tiempos(datos["Tiempos"]), "sus": sus}


def _fmt(x):
    return "n/d" if x is None else f"{x:.3f}"


def imprimir(res):
    for via, (por_campo, g, cer, wer) in res["campos"].items():
        cumple = "CUMPLE" if g["f1"] is not None and g["f1"] >= UMBRAL_F1_PROPUESTA else "NO CUMPLE"
        print(f"\n[{via}] F1 global {_fmt(g['f1'])} ({cumple} el criterio de {UMBRAL_F1_PROPUESTA}) | "
              f"precision {_fmt(g['precision'])} | recall {_fmt(g['recall'])} | CER {_fmt(cer)} | WER {_fmt(wer)}")
        for campo, c in por_campo.items():
            print(f"    {campo:<32} F1 {_fmt(c['f1'])}  (TP {c['tp']}, FP {c['fp']}, FN {c['fn']})")
    for via, p in res["personas"].items():
        print(f"\n[{via}] representantes y socios: capturadas {p['capturadas']} de {p['esperadas']} "
              f"(recall {_fmt(p['recall'])}, precision {_fmt(p['precision'])})")
    for via, t in res["tiempos"].items():
        print(f"\n[tiempos {via}] {t}")
    if res["sus"]:
        media = statistics.mean(r["puntaje"] for r in res["sus"])
        print(f"\n[SUS] promedio {media:.1f} de 100 (referencia {UMBRAL_SUS}), n={len(res['sus'])}")


def main(argv):
    if len(argv) >= 3 and argv[1] == "plantilla":
        crear_plantilla(argv[2])
        print("Plantilla creada:", argv[2])
    elif len(argv) == 5 and argv[1] == "extraer":
        datos = cargar_verificacion(argv[2])
        fecha = fecha_referencia_de(datos)
        if fecha is None:
            print("Falta fecha_referencia en la hoja Parametros del archivo de verificación: sin ella la vigencia "
                  "dependería del día de ejecución y la evaluación no se podría repetir.")
            return 2
        extraer_pdfs(datos["Documentos"], argv[3], argv[4], fecha)
        # El entorno queda junto a los resultados: sin él no se sabe con qué motor de OCR se obtuvieron.
        from idp_terceros.entorno import registrar_entorno
        registrar_entorno(os.path.join(argv[4], "entorno.json"))
    elif len(argv) >= 4 and argv[1] == "evaluar":
        imprimir(evaluar(cargar_verificacion(argv[2]), argv[3]))
    else:
        print(__doc__)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
