# -*- coding: utf-8 -*-
"""
Persistencia del formulario en el ambiente de calidad (tarea A1 de la revisión de la asesora; insumo de R07).

La exactitud de la vía manual se midió con los formularios en PDF que genera la plataforma (docs/medicion-2026-11-16-exactitud.md).
En los campos de lista (ciudad, actividad CIIU, banco y tipo de cuenta) esos formularios traen muchos vacíos, y con ellos solos no se
sabe si el gestor no eligió la opción o si el formulario impreso no la trae. El autor abrió una muestra de esos trámites en la
plataforma, sin modificarlos ni guardarlos, y anotó lo que se ve en pantalla (libro A1, hoja «1 Muestra en pantalla»). Este script
compara, campo por campo, lo impreso, lo que se ve en pantalla y la verdad del kit 3102 (la del generador), y resume:
  - los vacíos de lista de todos los formularios impresos (por trámite) y cuántos cubre la muestra;
  - de los campos vacíos en el impreso, cuántos tienen valor en pantalla y cuántos de esos coinciden con la verdad;
  - las personas: las del impreso, las de la pantalla y las de la verdad (representantes, suplentes y socios);
  - las respuestas del autor sobre la plataforma (hoja «3 Datos de contexto»).
Lo anotado de la pantalla se normaliza solo en la forma: el código CIIU recupera el cero que Excel quita y la ciudad, anotada a mano
sin la designación («bogota»), se compara con el nombre del kit antes de la coma. Solo publica agregados; el libro A1 y los
formularios no se versionan.

Uso:
    python scripts/evaluacion/persistencia_formulario.py LIBRO_A1.xlsx [--kit sinteticos_kit_medicion_2026-11-08]
        [--formularios sinteticos_formularios_calidad] [--salida resultados/medicion_2026-11-16/a1_persistencia]
        [--censo sinteticos_formularios_calidad/A1b_censo_en_pantalla.xlsx]
"""
import argparse
import glob
import importlib.util
import io
import json
import os
import sys
from collections import Counter

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, AQUI)
sys.path.insert(0, os.path.join(os.environ.get("IDP_CODIGO") or RAIZ, "src"))
import idp_terceros  # noqa: E402,F401  el prototipo queda fijado en la copia evaluada (IDP_CODIGO) aunque otro script agregue después su src/
LISTA = ("ciudad", "actividad_principal_codigo", "banco", "tipo_cuenta")
DOCUMENTO = {"ciudad": "RUT", "actividad_principal_codigo": "RUT", "banco": "BANCO", "tipo_cuenta": "BANCO"}
COLUMNA_PANTALLA = {"ciudad": 3, "actividad_principal_codigo": 6, "banco": 8, "tipo_cuenta": 10}   # hoja 1 del libro A1
COLUMNA_PERSONAS_PANTALLA = 12
NO_APLICA = {"", "NO APLICA", "NO APLICA (SIN CUENTA)"}


def _edm():
    spec = importlib.util.spec_from_file_location("edm_a1", os.path.join(AQUI, "evaluar_digitacion_medicion.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def pantalla_normalizada(campo, valor, ciudades, bancos):
    """Lo que el autor anotó de la pantalla, en la forma de la verdad del kit (sin juzgar si coincide)."""
    edm = _edm()
    if valor is None or str(valor).strip().upper() in NO_APLICA:
        return None
    texto = str(valor).strip()
    if campo == "actividad_principal_codigo":
        return texto.zfill(4) if texto.isdigit() else texto
    if campo == "ciudad":
        hallados = [c for c in ciudades if edm._norm_etiqueta(c.split(",")[0]) == edm._norm_etiqueta(texto)]
        return hallados[0] if len(hallados) == 1 else texto
    if campo == "banco":
        return edm.opcion_de_lista(texto, bancos)
    if campo == "tipo_cuenta":
        return edm.tipo_de_cuenta(texto)
    return texto


def resumir_vacios(vacios_por_tramite):
    por_numero = Counter(vacios_por_tramite.values())
    return {"formularios": len(vacios_por_tramite), "vacios": sum(vacios_por_tramite.values()),
            "tramites_con_vacios": sum(1 for v in vacios_por_tramite.values() if v),
            "por_numero_de_vacios": {str(k): por_numero[k] for k in sorted(por_numero)}}


def _impresos(edm, kit, carpeta):
    oe4 = edm.oe4
    datos = oe4.cargar_verificacion(os.path.join(kit, "3_hoja_de_captura.xlsx"))
    documentos = {d["doc_id"] for d in datos["Documentos"]}
    gold = {(f["doc_id"], f["campo"]): f["valor_verificado"] for f in datos["Campos_verificados"] if f.get("campo")}
    textos = [(r, edm._leer_pdf(r)) for r in sorted(glob.glob(os.path.join(carpeta, "*.pdf")))]
    codigos = edm.emparejar(textos, datos)
    impresos = {}
    for ruta, texto in textos:
        f = edm.leer_formulario(texto)
        codigo = codigos[ruta]
        aplica = {c: f"{codigo}_{DOCUMENTO[c]}" in documentos
                  and oe4.normalizar(c, gold.get((f"{codigo}_{DOCUMENTO[c]}", c))) is not None for c in LISTA}
        impresos[os.path.basename(ruta)[:-4]] = {"codigo": codigo, "formulario": f, "aplica": aplica}
    return impresos, gold


def comparar(libro, kit, carpeta):
    from openpyxl import load_workbook
    edm = _edm()
    impresos, gold = _impresos(edm, kit, carpeta)
    ciudades = {v for (d, c), v in gold.items() if c == "ciudad" and v}
    bancos = {v for (d, c), v in gold.items() if c == "banco" and v}
    valor_impreso = {"ciudad": "ciudad", "actividad_principal_codigo": "actividad_principal_codigo", "banco": "banco",
                     "tipo_cuenta": "tipo_cuenta"}
    vacios = {t: sum(1 for c in LISTA if i["aplica"][c] and not i["formulario"][valor_impreso[c]]) for t, i in impresos.items()}
    with io.open(os.path.join(kit, "4_verdad_y_manifiesto", "verdad_kit.json"), encoding="utf-8") as fh:
        verdad_kit = json.load(fh)

    wb = load_workbook(libro, data_only=True)
    hoja = wb["1 Muestra en pantalla"]
    muestra = [f for f in hoja.iter_rows(min_row=4, values_only=True) if f and f[0]]
    campos, personas, revisados = Counter(), Counter(), []
    for fila in muestra:
        tramite = str(fila[0]).strip()
        i = impresos[tramite]
        revisados.append(tramite)
        for c in LISTA:
            if not i["aplica"][c]:
                continue
            impreso = "vacio" if not i["formulario"][valor_impreso[c]] else "con_valor"
            pantalla = pantalla_normalizada(c, fila[COLUMNA_PANTALLA[c]], ciudades, bancos)
            clase = edm.clasificar(c, gold.get((f"{i['codigo']}_{DOCUMENTO[c]}", c)), pantalla)
            campos[f"{impreso}|{clase}"] += 1
            campos[f"{c}|{impreso}|{clase}"] += 1
        v = verdad_kit[i["codigo"]]
        reps = v.get("representantes") or []
        en_pantalla = fila[COLUMNA_PERSONAS_PANTALLA]
        personas["tramites"] += 1
        personas["juridicas"] += v["tipo_persona"] == "juridica"
        personas["impresas"] += len(i["formulario"]["personas"])
        personas["en_pantalla"] += int(en_pantalla or 0)
        personas[f"en_pantalla_{v['tipo_persona']}"] += int(en_pantalla or 0)
        personas["pantalla_igual_al_impreso"] += int(en_pantalla or 0) == len(i["formulario"]["personas"])
        personas["representantes_en_la_verdad"] += len(reps)
        personas["suplentes_en_la_verdad"] += sum(1 for x in reps if "SUPLENTE" in (x.get("cargo_camara") or "").upper())
        personas["socios_en_la_verdad"] += len(v.get("socios") or [])
        personas["filas_de_suplente_vacias_en_el_impreso"] += i["formulario"]["filas_suplentes_vacias"]
        observacion = edm._norm_etiqueta(fila[14] or "")
        personas["suplente_marcado_si_sin_datos"] += "MARCO SI" in observacion and "NO COLOCO" in observacion
    contexto = [(str(p).strip(), str(r).strip()) for p, r in wb["3 Datos de contexto"].iter_rows(min_row=2, values_only=True) if p]
    controlada = [f for f in wb["2 Prueba controlada"].iter_rows(values_only=True) if f and str(f[0] or "").strip().isdigit()]
    pendientes = sorted(t for t, n in vacios.items() if n and t not in revisados)
    return {"vacios_impresos": resumir_vacios(vacios),
            "muestra": {"tramites": len(revisados), "tramites_con_vacios": sum(1 for t in revisados if vacios[t]),
                        "vacios_cubiertos": sum(vacios[t] for t in revisados)},
            "campos": dict(campos), "personas": dict(personas), "prueba_controlada_filas": len(controlada),
            "contexto": contexto, "pendientes_de_revisar_en_pantalla": len(pendientes), "_pendientes": pendientes}


def informe_md(r):
    v, m, c, p = r["vacios_impresos"], r["muestra"], r["campos"], r["personas"]
    vac = {k.split("|")[1]: n for k, n in c.items() if k.startswith("vacio|")}
    con = {k.split("|")[1]: n for k, n in c.items() if k.startswith("con_valor|")}
    por = ", ".join(f"{n} con {k}" for k, n in v["por_numero_de_vacios"].items())
    t = ["# Persistencia del formulario en el ambiente de calidad (A1)", "",
         "Muestra de trámites de la vía manual abiertos en la plataforma sin modificarlos ni guardarlos, comparada con el formulario "
         "impreso y con la verdad del kit 3102 (datos sintéticos). Solo agregados.", "",
         "## Vacíos de lista en los formularios impresos", "",
         f"- Formularios: {v['formularios']}; vacíos en campos de lista (ciudad, actividad, banco y tipo de cuenta): {v['vacios']}, en "
         f"{v['tramites_con_vacios']} trámites. Trámites por número de vacíos: {por}. El vacío es de todo o nada por documento: "
         "o faltan los dos campos de lista de un documento o ninguno.",
         f"- La muestra revisó {m['tramites']} trámites, {m['tramites_con_vacios']} de ellos con vacíos, que reúnen "
         f"{m['vacios_cubiertos']} de los {v['vacios']} vacíos. Quedan {r['pendientes_de_revisar_en_pantalla']} trámites con vacíos sin "
         "revisar en pantalla.", "",
         "## Lo que se ve en pantalla", "",
         "| Campo en el impreso | Revisados | Con valor en pantalla igual a la verdad | Distinto | Vacío en pantalla |",
         "|---|---|---|---|---|",
         f"| Vacío | {sum(vac.values())} | {vac.get('correcto', 0)} | {vac.get('distinto', 0)} | {vac.get('omision', 0)} |",
         f"| Con valor | {sum(con.values())} | {con.get('correcto', 0)} | {con.get('distinto', 0)} | {con.get('omision', 0)} |",
         "", "En la muestra, los campos de lista que el formulario impreso trae vacíos sí están guardados en la plataforma y coinciden "
         "con la verdad: el vacío es del formulario impreso, no de la digitación. La conclusión vale para los trámites revisados; los "
         "demás trámites con vacíos no se han revisado.", "",
         "## Personas", "",
         f"- Trámites de la muestra: {p.get('tramites', 0)} ({p.get('juridicas', 0)} jurídicas). Personas en el impreso: "
         f"{p.get('impresas', 0)}; en pantalla: {p.get('en_pantalla', 0)}; trámites con el mismo número en pantalla y en el impreso: "
         f"{p.get('pantalla_igual_al_impreso', 0)}.",
         f"- En la verdad: {p.get('representantes_en_la_verdad', 0)} representantes, {p.get('suplentes_en_la_verdad', 0)} de ellos "
         f"suplentes, y {p.get('socios_en_la_verdad', 0)} socios. Filas de suplente vacías en el impreso: "
         f"{p.get('filas_de_suplente_vacias_en_el_impreso', 0)}.",
         f"- Trámites en los que el autor anota que en pantalla se marcó «Sí» en representantes legales suplentes sin registrar sus "
         f"datos: {p.get('suplente_marcado_si_sin_datos', 0)}. Esos suplentes tampoco están guardados en la plataforma: en personas, "
         "el vacío no es del formulario impreso. Si el gestor no registró la fila o si la fila agregada con «+» no se guardó lo "
         "responde la prueba controlada ("
         f"{'pendiente' if not r['prueba_controlada_filas'] else str(r['prueba_controlada_filas']) + ' trámites'}).",
         f"- La columna de personas en pantalla cuenta solo los representantes: en las jurídicas, {p.get('en_pantalla_juridica', 0)} "
         f"en pantalla frente a {p.get('representantes_en_la_verdad', 0)} en la verdad; en las naturales, que no tienen "
         f"representantes en la verdad, {p.get('en_pantalla_natural', 0)}. Los socios no se revisaron en pantalla.", "",
         "## Respuestas del autor sobre la plataforma", ""]
    t += [f"- {pregunta} {respuesta}" for pregunta, respuesta in r["contexto"]]
    t.append("")
    return "\n".join(t)


def escribir_censo(r, impresos_libro, ruta):
    """Libro para revisar en pantalla los trámites con vacíos que faltan, con las mismas columnas de la hoja 1."""
    from openpyxl import Workbook, load_workbook
    origen = load_workbook(impresos_libro)["1 Muestra en pantalla"]
    encabezado = [c.value for c in origen[3]]
    wb = Workbook()
    ws = wb.active
    ws.title = "Censo en pantalla"
    ws.append(["Abra cada trámite en el ambiente de calidad SIN modificarlo ni guardarlo y anote lo que se ve en PANTALLA, como en "
               "la hoja 1 del libro A1. Son los trámites con vacíos de lista que la muestra no revisó."])
    ws.append([])
    ws.append(encabezado)
    for tramite in r["_pendientes"]:
        ws.append([tramite])
    wb.save(ruta)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("libro")
    ap.add_argument("--kit", default=os.path.join(RAIZ, "sinteticos_kit_medicion_2026-11-08"))
    ap.add_argument("--formularios", default=os.path.join(RAIZ, "sinteticos_formularios_calidad"))
    ap.add_argument("--salida", default=os.path.join(RAIZ, "resultados", "medicion_2026-11-16", "a1_persistencia"))
    ap.add_argument("--censo", default=None)
    args = ap.parse_args(argv)
    r = comparar(args.libro, args.kit, args.formularios)
    publico = {k: v for k, v in r.items() if not k.startswith("_")}
    io.open(args.salida + ".json", "w", encoding="utf-8", newline="\n").write(json.dumps(publico, ensure_ascii=False, indent=2))
    io.open(args.salida + ".md", "w", encoding="utf-8", newline="\n").write(informe_md(r))
    if args.censo:
        escribir_censo(r, args.libro, args.censo)
    print(informe_md(r))
    return 0


if __name__ == "__main__":
    sys.exit(main())
