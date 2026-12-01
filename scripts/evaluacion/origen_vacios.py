# -*- coding: utf-8 -*-
"""
Origen de los vacíos de la vía manual y auditoría del lector de formularios (revisión de la asesora, R07; comentarios 95 y 97).

La exactitud de la vía manual (docs/medicion-2026-11-16-exactitud.md) leyó lo guardado de los formularios en PDF de la plataforma con
el lector del proyecto (evaluar_digitacion_medicion.leer_formulario, sobre pdfplumber). Todos los fallos fueron campos de lista
vacíos. Para cada vacío este script responde, sin cambiar la regla registrada:
  1. ¿El formulario impreso también está vacío? Segunda lectura con otro motor (pdftotext de poppler, independiente de pdfplumber):
     se busca en todo el impreso un valor con la forma de las opciones de la plataforma (ciudad «CO-dd-…», código CIIU del kit
     seguido de « - », «n - <banco del kit>», «dd - Cuenta…»). Si la encuentra, el vacío es un error del lector. Antes, la misma
     segunda lectura se valida con los campos en los que el lector sí leyó un valor: ese valor debe aparecer en el impreso.
  2. ¿El valor está guardado en la plataforma? Con lo que el autor vio en pantalla (libro A1, hoja 1, y el censo A1b, si existe):
     vacío en el impreso y guardado en la plataforma (el vacío es del formulario impreso), vacío también en la plataforma, o sin
     revisar en pantalla.
  3. Patrones descriptivos: por sesión, documento y tipo de persona; si el vacío es de todo o nada por documento; y su relación con
     la fecha del RUT que la plataforma no admitía.
  4. Conclusión, según los datos: los vacíos se explican por el formulario; se explican por la sesión (no quedaron guardados); o no
     se puede separar (incluye el caso de vacíos sin revisar en pantalla).
También arma la plantilla de la segunda lectura del autor (A5: transcripción a mano de los campos comparados, sin la salida del
programa) y, cuando está diligenciada, la compara con el lector: acuerdo exacto con su intervalo de Wilson y discrepancias por campo.

En una fila de pantalla revisada (con al menos un valor anotado), una celda vacía cuenta como vacío en pantalla; «no aplica» no cuenta.
Solo publica agregados; ni los formularios ni los libros se versionan.

Uso:
    python scripts/evaluacion/origen_vacios.py [--pantalla LIBRO_A1.xlsx [LIBRO_A1b.xlsx]] [--a5 LIBRO_A5.xlsx]
        [--plantilla-a5 sinteticos_formularios_calidad/A5_segunda_lectura.xlsx]
        [--salida resultados/medicion_2026-11-16/r07_origen_vacios]
"""
import argparse
import glob
import importlib.util
import io
import json
import os
import re
import subprocess
import sys
import unicodedata
from collections import Counter, defaultdict

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, AQUI)
sys.path.insert(0, os.path.join(os.environ.get("IDP_CODIGO") or RAIZ, "src"))
import idp_terceros  # noqa: E402,F401  el prototipo queda fijado en la copia evaluada (IDP_CODIGO) aunque otro script agregue después su src/
KIT = os.path.join(RAIZ, "sinteticos_kit_medicion_2026-11-08")
APUNTES = os.path.join(RAIZ, "sinteticos_kit_medicion_2026-11-15_4gestores", "7_hoja_de_apuntes.xlsx")
AJUSTES = os.path.join(RAIZ, "docs", "medicion-2026-11-16-ajustes.yaml")
FORMULARIOS = os.path.join(RAIZ, "sinteticos_formularios_calidad")
FECHA_SESION = "2026-11-16"
LISTA = ("ciudad", "actividad_principal_codigo", "banco", "tipo_cuenta")
DOCUMENTO = {"ciudad": "RUT", "actividad_principal_codigo": "RUT", "banco": "BANCO", "tipo_cuenta": "BANCO"}
GUARDADO = "vacío en el impreso, guardado en la plataforma"
NO_GUARDADO = "vacío en el impreso y en la plataforma"
SIN_REVISAR = "vacío en el impreso, sin revisar en pantalla"
LECTOR = "leído mal por el programa"
ETIQUETAS = {"direccion_principal": "Dirección", "ciudad": "Ciudad", "correo_electronico": "Correo Electrónico",
             "telefono_1": "Número de teléfono N°1", "actividad_principal_codigo": "Código de Actividad económica (CIIU)",
             "fecha_generacion_documento": "Fecha junto al adjunto del RUT (…_ci.pdf)", "banco": "Banco",
             "nombre_titular": "Titular de la cuenta", "tipo_cuenta": "Tipo de Cuenta", "numero_cuenta": "N° de cuenta bancaria",
             "fecha_expedicion": "Fecha junto al adjunto del documento"}
VACIO_A5 = {"", "(VACIO)", "VACIO", "-"}


def _cargar(nombre, archivo):
    spec = importlib.util.spec_from_file_location(nombre, os.path.join(AQUI, archivo))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def _sin_tildes(texto):
    t = unicodedata.normalize("NFKD", str(texto or ""))
    return "".join(c for c in t if not unicodedata.combining(c)).upper()


def _colapsar(texto):
    return re.sub(r"\s+", " ", _sin_tildes(texto))


# ------------------------------------------------------------------------------------------------------------ lectura
def segunda_lectura(texto, campo, canon):
    """True si el impreso (texto de la segunda lectura) trae un valor con la forma de las opciones del campo."""
    t = _colapsar(texto)
    if campo == "ciudad":
        return bool(re.search(r"CO-\d{2}-\S", t))
    if campo == "actividad_principal_codigo":
        return any(re.search(rf"(?<!\d){re.escape(c)}\s*-\s*\S", t) for c in canon["ciiu"])
    if campo == "banco":
        return any(re.search(rf"(?<!\d)\d{{1,4}}\s*-\s*{re.escape(_colapsar(b))}(?![A-Z])", t) for b in canon["bancos"])
    if campo == "tipo_cuenta":
        return bool(re.search(r"(?<!\d)\d{2}\s*-\s*CUENTA", t))
    raise ValueError(campo)


def valor_presente(valor, texto, campo):
    """True si el valor que leyó el programa aparece en la segunda lectura del mismo impreso."""
    t, v = _colapsar(texto), _colapsar(valor)
    if campo == "actividad_principal_codigo":
        return bool(re.search(rf"(?<!\d){re.escape(v)}\s*-", t))
    return v in t


def _pdftotext(ruta):
    r = subprocess.run(["pdftotext", "-layout", "-enc", "UTF-8", ruta, "-"], capture_output=True, check=True)
    return r.stdout.decode("utf-8", errors="replace")


# ------------------------------------------------------------------------------------------------------------ clasificación
def clasificar_vacio(segunda, pantalla):
    if segunda:
        return LECTOR
    if pantalla in ("correcto", "distinto"):
        return GUARDADO
    if pantalla == "omision":
        return NO_GUARDADO
    return SIN_REVISAR


def conclusion(conteo):
    g, p, s = conteo.get(GUARDADO, 0), conteo.get(NO_GUARDADO, 0), conteo.get(SIN_REVISAR, 0)
    if s == 0 and p == 0 and g > 0:
        return "formulario"
    if s == 0 and g == 0 and p > 0:
        return "sesion"
    if g == p == s == 0 and conteo.get(LECTOR):
        return "lector"
    return "no_se_puede_separar"


def acuerdo(pares):
    """pares: (campo, lectura A, lectura B) en forma canónica (None = vacío)."""
    edm = _cargar("edm_r07", "evaluar_digitacion_medicion.py")
    ryw = _cargar("ryw_r07", "ric_y_wilson.py")
    iguales, discrepancias = 0, defaultdict(Counter)
    for campo, a, b in pares:
        na = edm.oe4.normalizar(campo, a) if a is not None else None
        nb = edm.oe4.normalizar(campo, b) if b is not None else None
        if na == nb:
            iguales += 1
        else:
            discrepancias[campo]["uno_vacio" if (na is None) != (nb is None) else "distinto"] += 1
    n = len(pares)
    return {"campos": n, "iguales": iguales, "wilson_95": list(ryw.wilson(iguales, n)) if n else None,
            "discrepancias": {c: dict(v) for c, v in discrepancias.items()}}


# ------------------------------------------------------------------------------------------------------------ datos
class Contexto:
    def __init__(self, kit=KIT, apuntes=APUNTES, ajustes=AJUSTES, formularios=FORMULARIOS):
        self.edm = edm = _cargar("edm_r07", "evaluar_digitacion_medicion.py")
        self.pf = _cargar("pf_r07", "persistencia_formulario.py")
        oe4 = edm.oe4
        datos = oe4.cargar_verificacion(os.path.join(kit, "3_hoja_de_captura.xlsx"))
        self.documentos = {d["doc_id"] for d in datos["Documentos"]}
        self.par_de = {d["doc_id"].split("_")[0]: re.match(r"(PAR-\d+)", d.get("observaciones") or "").group(1)
                       for d in datos["Documentos"] if re.match(r"PAR-\d+", d.get("observaciones") or "")}
        self.gold = {(f["doc_id"], f["campo"]): f["valor_verificado"] for f in datos["Campos_verificados"] if f.get("campo")}
        valores = lambda c: {v for (d, k), v in self.gold.items() if k == c and v}  # noqa: E731
        self.ciudades, self.bancos = valores("ciudad"), valores("banco")
        self.canon = {"ciiu": valores("actividad_principal_codigo"), "bancos": self.bancos}
        self.sesion_de, self.excluidos = edm._par_y_sesion(apuntes, ajustes)
        rutas = sorted(glob.glob(os.path.join(formularios, "*.pdf")))
        textos = [(r, edm._leer_pdf(r)) for r in rutas]
        codigos = edm.emparejar(textos, datos)
        self.formularios = []
        for ruta, texto in textos:
            codigo = codigos[ruta]
            par = self.par_de[codigo]
            self.formularios.append({"tramite": os.path.basename(ruta)[:-4], "ruta": ruta, "codigo": codigo,
                                     "grupo": "excluido" if par in self.excluidos else "principal",
                                     "sesion": self.sesion_de.get(par), "f": edm.leer_formulario(texto)})

    def aplica(self, codigo, campo, documento):
        doc = f"{codigo}_{documento}"
        return doc in self.documentos and self.edm.oe4.normalizar(campo, self.gold.get((doc, campo))) is not None

    def pantalla(self, libros):
        """{(trámite, campo): clase frente a la verdad} de lo anotado en pantalla."""
        from openpyxl import load_workbook
        salida = {}
        por_tramite = {x["tramite"]: x for x in self.formularios}
        for libro in libros or []:
            ws = load_workbook(libro, data_only=True).worksheets[0]
            for fila in ws.iter_rows(min_row=4, values_only=True):
                if not fila or not str(fila[0] or "").strip().isdigit() or str(fila[0]).strip() not in por_tramite:
                    continue
                celdas = {c: fila[self.pf.COLUMNA_PANTALLA[c]] for c in LISTA}
                if all(v in (None, "") for v in celdas.values()):
                    continue                                           # fila sin revisar
                x = por_tramite[str(fila[0]).strip()]
                for c, v in celdas.items():
                    if not self.aplica(x["codigo"], c, DOCUMENTO[c]):
                        continue
                    valor = self.pf.pantalla_normalizada(c, v, self.ciudades, self.bancos)
                    salida[(x["tramite"], c)] = self.edm.clasificar(c, self.gold.get((f"{x['codigo']}_{DOCUMENTO[c]}", c)), valor)
        return salida


def analizar(ctx, libros_pantalla=None):
    pantalla = ctx.pantalla(libros_pantalla)
    validacion, vacios = defaultdict(Counter), []
    por_documento = Counter()
    for x in ctx.formularios:
        f, texto2 = x["f"], _pdftotext(x["ruta"])
        vacios_doc = Counter()
        for c in LISTA:
            if not ctx.aplica(x["codigo"], c, DOCUMENTO[c]):
                continue
            if f[c]:
                validacion[c]["con_valor"] += 1
                validacion[c]["presente_en_la_segunda_lectura"] += valor_presente(f[c], texto2, c)
                continue
            vacios_doc[DOCUMENTO[c]] += 1
            seg = segunda_lectura(texto2, c, ctx.canon)
            vacios.append({"tramite": x["tramite"], "grupo": x["grupo"], "sesion": x["sesion"], "documento": DOCUMENTO[c],
                           "tipo_persona": f["tipo_persona"], "campo": c, "segunda_lectura_con_valor": seg,
                           "clase": clasificar_vacio(seg, pantalla.get((x["tramite"], c)))})
        for doc in ("RUT", "BANCO"):
            campos_doc = [c for c in LISTA if DOCUMENTO[c] == doc and ctx.aplica(x["codigo"], c, doc)]
            if campos_doc:
                por_documento[f"{doc}|{vacios_doc[doc]}_de_{len(campos_doc)}"] += 1
    # fecha del RUT no admitida por la plataforma frente a las listas vacías del RUT
    cruce_fecha = Counter()
    for x in ctx.formularios:
        doc = f"{x['codigo']}_RUT"
        admitida = ctx.edm.rut_admitido(ctx.gold.get((doc, "fecha_generacion_documento")), FECHA_SESION)
        vacio_rut = any(v["tramite"] == x["tramite"] and v["documento"] == "RUT" for v in vacios)
        cruce_fecha[f"fecha_{'admitida' if admitida else 'no_admitida'}|listas_del_rut_{'vacias' if vacio_rut else 'con_valor'}"] += 1
    # ¿todo o nada por trámite? En los trámites con certificación bancaria, listas del RUT y del banco juntas
    juntos = Counter()
    for x in ctx.formularios:
        if not any(ctx.aplica(x["codigo"], c, "BANCO") for c in LISTA if DOCUMENTO[c] == "BANCO"):
            continue
        rut = any(v["tramite"] == x["tramite"] and v["documento"] == "RUT" for v in vacios)
        banco = any(v["tramite"] == x["tramite"] and v["documento"] == "BANCO" for v in vacios)
        juntos["ambas_vacias" if rut and banco else "ambas_con_valor" if not (rut or banco) else "mixtas"] += 1
    principal = [v for v in vacios if v["grupo"] == "principal"]
    clases = Counter(v["clase"] for v in principal)
    tramites_por_sesion = Counter(x["sesion"] for x in ctx.formularios if x["grupo"] == "principal")
    return {
        "formularios": len(ctx.formularios),
        "validacion_de_la_segunda_lectura": {c: dict(v) for c, v in validacion.items()},
        "vacios_todos": len(vacios), "vacios_principal": len(principal),
        "segunda_lectura_con_valor_en_vacios": sum(v["segunda_lectura_con_valor"] for v in vacios),
        "clases_principal": dict(clases), "clases_todos": dict(Counter(v["clase"] for v in vacios)),
        "por_sesion": {s: {"tramites": tramites_por_sesion[s],
                           "tramites_con_vacios": len({v["tramite"] for v in principal if v["sesion"] == s}),
                           "vacios": sum(1 for v in principal if v["sesion"] == s)} for s in sorted(tramites_por_sesion)},
        "por_documento_y_tipo": dict(Counter(f"{v['documento']}|{v['tipo_persona']}" for v in principal)),
        "documentos_por_vacios": dict(por_documento),
        "fecha_rut_y_listas_del_rut": dict(cruce_fecha),
        "tramites_con_certificacion_rut_y_banco": dict(juntos),
        "pantalla_revisada": len({t for t, _ in pantalla}),
        "conclusion": conclusion(clases),
    }


# ------------------------------------------------------------------------------------------------------------ A5
def _filas_a5(ctx):
    edm = ctx.edm
    for x in ctx.formularios:
        for tipo, campos in edm.CAMPOS.items():
            documento = edm.SUFIJO_DOC[tipo]
            for campo in campos:
                if not ctx.aplica(x["codigo"], campo, documento):
                    continue
                if campo == "fecha_generacion_documento" and not edm.rut_admitido(
                        ctx.gold.get((f"{x['codigo']}_{documento}", campo)), FECHA_SESION):
                    continue
                yield x, tipo, documento, campo


def escribir_plantilla_a5(ctx, ruta):
    from openpyxl import Workbook
    wb = Workbook()
    ws = wb.active
    ws.title = "Segunda lectura"
    ws.append(["Copie de cada formulario impreso (sinteticos_formularios_calidad/<trámite>.pdf) lo que dice en el campo indicado, "
               "tal como aparece. Si el campo está vacío escriba (vacío). No consulte la salida del programa ni los informes."])
    ws.append([])
    ws.append(["Trámite", "Documento", "Campo", "Etiqueta en el formulario", "Lo que dice el impreso", "Observación"])
    for x, tipo, documento, campo in _filas_a5(ctx):
        ws.append([x["tramite"], documento, campo, ETIQUETAS[campo]])
    wb.save(ruta)


def _canonico(ctx, campo, valor, tipo=None):
    edm = ctx.edm
    if valor is None or _sin_tildes(str(valor).strip()) in VACIO_A5:
        return None
    texto = str(valor).strip()
    if campo == "ciudad":
        o = edm.opcion_de_lista(texto, ctx.ciudades)
        o = edm.ciudad_por_componente(o, ctx.ciudades) if o == texto else o
        return o if o in ctx.ciudades else ctx.pf.pantalla_normalizada("ciudad", texto, ctx.ciudades, ctx.bancos)
    if campo == "banco":
        return edm.opcion_de_lista(texto, ctx.bancos)
    if campo == "tipo_cuenta":
        return edm.tipo_de_cuenta(texto)
    if campo == "actividad_principal_codigo":
        m = re.match(r"\s*(\d{3,4})", texto)
        return m.group(1).zfill(4) if m else texto
    return texto


def comparar_a5(ctx, libro):
    from openpyxl import load_workbook
    anotado = {}
    for fila in load_workbook(libro, data_only=True).worksheets[0].iter_rows(min_row=4, values_only=True):
        if fila and str(fila[0] or "").strip().isdigit():
            anotado[(str(fila[0]).strip(), fila[1], fila[2])] = fila[4]
    pares, faltan = [], 0
    for x, tipo, documento, campo in _filas_a5(ctx):
        clave = (x["tramite"], documento, campo)
        if clave not in anotado or anotado[clave] in (None, ""):
            faltan += 1
            continue
        f = x["f"]
        programa = f["fechas"].get(tipo) if campo.startswith("fecha") else f[campo]
        pares.append((campo, _canonico(ctx, campo, programa, tipo), _canonico(ctx, campo, anotado[clave], tipo)))
    return dict(acuerdo(pares), filas_sin_anotar=faltan)


# ------------------------------------------------------------------------------------------------------------ informe
CONCLUSIONES = {"formulario": "los vacíos se explican por el formulario impreso: los valores están guardados en la plataforma",
                "sesion": "los vacíos se explican por la sesión: los valores no quedaron guardados en la plataforma",
                "lector": "los vacíos son errores del lector del programa",
                "no_se_puede_separar": "con los datos disponibles no se puede separar el formulario de la sesión"}


def _p(x):
    return f"{x:.3f}".replace(".", ",")


def informe_md(r, a5=None):
    cp, val = r["clases_principal"], r["validacion_de_la_segunda_lectura"]
    con = sum(v.get("con_valor", 0) for v in val.values())
    pres = sum(v.get("presente_en_la_segunda_lectura", 0) for v in val.values())
    t = ["# Origen de los vacíos de la vía manual y auditoría del lector (R07)", "",
         f"Formularios impresos de la vía manual: {r['formularios']} (datos sintéticos del kit 3102). Vacíos en campos de lista: "
         f"{r['vacios_principal']} en los trámites del análisis y {r['vacios_todos']} contando el par excluido. Regla registrada sin "
         "cambios (docs/medicion-2026-11-16-exactitud.md); esto la audita. Solo agregados.", "",
         "## 1. ¿El formulario impreso también está vacío?", "",
         "Segunda lectura con pdftotext (poppler), un motor distinto del lector del proyecto (pdfplumber).", "",
         f"- Validación: en los campos de lista en que el lector leyó un valor ({con}), la segunda lectura encuentra ese mismo valor en "
         f"{pres}: " + "; ".join(f"{c} {v.get('presente_en_la_segunda_lectura', 0)} de {v.get('con_valor', 0)}"
                                 for c, v in sorted(val.items())) + ".",
         f"- En los {r['vacios_todos']} vacíos, la segunda lectura encuentra un valor de lista en {r['segunda_lectura_con_valor_en_vacios']}: "
         f"{'ninguno es un error del lector; el impreso también está vacío' if not r['segunda_lectura_con_valor_en_vacios'] else 'esos son errores del lector'}.",
         "", "## 2. ¿El valor está guardado en la plataforma?", "",
         f"Con lo que el autor vio en pantalla (trámites revisados: {r['pantalla_revisada']}).", "",
         "| Origen | Vacíos (trámites del análisis) |", "|---|---|"]
    for clase in (GUARDADO, NO_GUARDADO, SIN_REVISAR, LECTOR):
        t.append(f"| {clase} | {cp.get(clase, 0)} |")
    t += ["", "## 3. Patrones", "", "| Sesión | Trámites | Trámites con vacíos | Vacíos |", "|---|---|---|---|"]
    for s, v in r["por_sesion"].items():
        t.append(f"| {s} | {v['tramites']} | {v['tramites_con_vacios']} | {v['vacios']} |")
    docs, fe, jt = r["documentos_por_vacios"], r["fecha_rut_y_listas_del_rut"], r["tramites_con_certificacion_rut_y_banco"]
    tipos = {"juridica": "jurídica", "natural": "natural"}
    t += ["", "- Vacíos por documento y tipo de persona (trámites del análisis): "
          + ", ".join(f"{k.split('|')[0]} de persona {tipos[k.split('|')[1]]} {n}" for k, n in sorted(r["por_documento_y_tipo"].items()))
          + ".",
          "- Documentos por campos de lista vacíos (todos los formularios): "
          + ", ".join(f"{k.split('|')[0]} con {k.split('|')[1].replace('_de_', ' de ')} vacíos: {n}" for k, n in sorted(docs.items()))
          + f". Documentos con un solo campo vacío de dos: {sum(n for k, n in docs.items() if k.endswith('|1_de_2'))}.",
          f"- Trámites con certificación bancaria: listas del RUT y del banco vacías a la vez {jt.get('ambas_vacias', 0)}, con valor a "
          f"la vez {jt.get('ambas_con_valor', 0)}, mixtas {jt.get('mixtas', 0)}.", "",
          "| Fecha del RUT | Listas del RUT con valor | Listas del RUT vacías |", "|---|---|---|",
          f"| Admitida por la plataforma | {fe.get('fecha_admitida|listas_del_rut_con_valor', 0)} | "
          f"{fe.get('fecha_admitida|listas_del_rut_vacias', 0)} |",
          f"| No admitida (más de 30 días) | {fe.get('fecha_no_admitida|listas_del_rut_con_valor', 0)} | "
          f"{fe.get('fecha_no_admitida|listas_del_rut_vacias', 0)} |", "",
          "## 4. Conclusión", "", f"Con los datos de hoy, {CONCLUSIONES[r['conclusion']]}."]
    if cp.get(SIN_REVISAR):
        t.append(f"Quedan {cp[SIN_REVISAR]} vacíos sin revisar en pantalla; con el censo (libro A1b) la conclusión se recalcula.")
    t += ["", "## 5. Segunda lectura independiente del autor (A5)", ""]
    if a5 is None:
        t.append("Pendiente: el autor transcribe a mano los campos comparados (plantilla A5), sin ver la salida del programa.")
    else:
        w = a5["wilson_95"]
        t.append(f"Campos comparados: {a5['campos']} (sin anotar: {a5['filas_sin_anotar']}). Acuerdo exacto entre la transcripción "
                 f"del autor y el lector: {a5['iguales']} ({_p(a5['iguales'] / a5['campos'])}; IC 95 % de Wilson: {_p(w[0])} a "
                 f"{_p(w[1])}).")
        d = ", ".join(f"{c}: " + ", ".join(f"{k.replace('_', ' ')} {n}" for k, n in v.items()) for c, v in sorted(a5["discrepancias"].items()))
        t.append(f"Discrepancias por campo: {d or 'ninguna'}.")
    t.append("")
    return "\n".join(t)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--pantalla", nargs="*", default=[])
    ap.add_argument("--a5", default=None)
    ap.add_argument("--plantilla-a5", default=None)
    ap.add_argument("--salida", default=os.path.join(RAIZ, "resultados", "medicion_2026-11-16", "r07_origen_vacios"))
    args = ap.parse_args(argv)
    ctx = Contexto()
    if args.plantilla_a5:
        escribir_plantilla_a5(ctx, args.plantilla_a5)
    r = analizar(ctx, args.pantalla)
    a5 = comparar_a5(ctx, args.a5) if args.a5 else None
    if a5:
        r["a5"] = a5
    io.open(args.salida + ".json", "w", encoding="utf-8", newline="\n").write(json.dumps(r, ensure_ascii=False, indent=2))
    io.open(args.salida + ".md", "w", encoding="utf-8", newline="\n").write(informe_md(r, a5))
    print(informe_md(r, a5))
    return 0


if __name__ == "__main__":
    sys.exit(main())
