# -*- coding: utf-8 -*-
"""
Arma la hoja `Tiempos` de la plantilla de verificación desde el registro detallado de la medición (M4-a del plan de trabajo).

`analizar_tiempos.py` empareja la vía manual y la asistida por `tramite_id`. En la medición cada trámite tiene su propio
consecutivo y un par de trámites gemelos puede repetirse con varios gestores, así que el identificador del análisis tiene que ser
único por par y gestor (por ejemplo `PAR-01-G01`): con el código del par solo, el tiempo de un gestor pisaría el de otro.

Entrada: un libro de Excel con la hoja `Tiempos_detalle`, con una fila por trámite medido y estas columnas (se aceptan acentos,
mayúsculas y los sinónimos más comunes):
    par, gestor (o codigo_sesion, o puesto), via (manual o asistida), minutos (o tiempo_activo_min), orden (1 si esa vía se
    hizo primero, 2 si segundo)
y, opcionales, incompleto (o incompleto_si_no: sí o no, para marcar el par), estrato, flujo, tipo_persona, observaciones.

Salida: una COPIA del libro con la hoja `Tiempos` reemplazada (nunca se sobrescribe el libro de entrada). La copia de análisis NO
conserva la hoja de detalle, porque puede traer horas del día y las horas permiten saber quién estaba en un puesto a esa hora; con
`--conservar-detalle` se deja. Si algo no es confiable
(vía desconocida, minutos que no son un número positivo, orden distinto de 1 o 2, una vía repetida dentro de un par y gestor,
dos vías con el mismo orden), no se escribe nada y se informa cada problema con su par y su gestor, sin repetir los valores.

Un par marcado incompleto sale del análisis y se cuenta; un par con una sola vía se conserva y se cuenta aparte.

Uso:
    python scripts/evaluacion/preparar_tiempos.py captura.xlsx [--hoja Tiempos_detalle] [--salida captura_con_tiempos.xlsx]
        [--conservar-detalle]
"""
import argparse
import os
import sys
import unicodedata
from collections import Counter, defaultdict

COLUMNAS_TIEMPOS = ["tramite_id", "via", "minutos", "flujo", "tipo_persona", "observaciones", "orden", "gestor", "par", "estrato"]
OBLIGATORIAS = ("par", "gestor", "via", "minutos", "orden")
SINONIMOS = {
    "par": ["par", "par_id", "id_par", "pareja", "codigo_par"],
    "gestor": ["gestor", "gestor_id", "id_gestor", "codigo_gestor", "cod_gestor", "codigo_sesion", "puesto"],
    "via": ["via", "via_de_trabajo"],
    "minutos": ["minutos", "tiempo_activo", "tiempo_activo_min", "tiempo_activo_minutos", "minutos_activos", "tiempo_min"],
    "orden": ["orden", "orden_via", "orden_de_la_via"],
    "incompleto": ["incompleto", "par_incompleto", "incompleto_si_no"],
    "estrato": ["estrato"], "flujo": ["flujo"], "tipo_persona": ["tipo_persona"], "observaciones": ["observaciones", "observacion"],
}
VIAS = {"manual": "manual", "asistida": "asistida", "asistido": "asistida"}
MARCAS_DE_HORA = {"hora", "horas", "inicio", "fin"}   # una duración (interrupciones_min) no es una hora del día
SI = {"si", "s", "1", "true", "verdadero", "x"}


def _sin_acentos(texto):
    return "".join(c for c in unicodedata.normalize("NFKD", str(texto)) if not unicodedata.combining(c))


def normalizar_nombre(nombre):
    texto = _sin_acentos(nombre or "").lower()
    texto = "".join(c if c.isalnum() else "_" for c in texto)
    return "_".join(p for p in texto.split("_") if p)


def normalizar_filas(filas):
    """Renombra las columnas a los nombres canónicos (par, gestor, via, minutos, orden, ...)."""
    canon = {alias: nombre for nombre, alias_lista in SINONIMOS.items() for alias in alias_lista}
    salida = []
    for f in filas:
        nueva = {}
        for clave, valor in f.items():
            nombre = normalizar_nombre(clave)
            nueva.setdefault(canon.get(nombre, nombre), valor)
        salida.append(nueva)
    return salida


def _es_si(valor):
    return normalizar_nombre(valor) in SI if valor is not None else False


def _vacia(fila):
    return all(v is None or str(v).strip() == "" for v in fila.values())


def preparar(filas):
    """{'tiempos': filas de la hoja Tiempos, 'resumen': conteos, 'errores': [mensajes]}. No imprime ningún valor medido."""
    errores = []
    filas = [f for f in filas if not _vacia(f)]
    presentes = set().union(*[set(f) for f in filas]) if filas else set()
    for columna in OBLIGATORIAS:
        if columna not in presentes:
            errores.append(f"Falta la columna «{columna}» en el registro detallado.")
    if errores or not filas:
        return {"tiempos": [], "errores": errores or ["El registro detallado está vacío."], "resumen": {}}

    grupos = defaultdict(list)
    for n, f in enumerate(filas, start=2):
        par, gestor = str(f.get("par") or "").strip(), str(f.get("gestor") or "").strip()
        donde = f"Par {par or '(sin par)'}, gestor {gestor or '(sin gestor)'} (fila {n})"
        if not par or not gestor:
            errores.append(f"{donde}: falta el par o el gestor.")
            continue
        via = VIAS.get(normalizar_nombre(f.get("via")))
        if via is None:
            errores.append(f"{donde}: vía no reconocida (use manual o asistida).")
            continue
        incompleto = _es_si(f.get("incompleto"))
        try:
            minutos = float(f.get("minutos"))
            if minutos <= 0:
                raise ValueError
        except (TypeError, ValueError):
            minutos = None
            if not incompleto:
                errores.append(f"{donde}: los minutos deben ser un número positivo.")
        try:
            orden = int(f.get("orden"))
            if orden not in (1, 2):
                raise ValueError
        except (TypeError, ValueError):
            orden = None
            errores.append(f"{donde}: el orden debe ser 1 o 2.")
        grupos[(par, gestor)].append({"via": via, "minutos": minutos, "orden": orden, "incompleto": incompleto,
                                      "fila": f})

    completos, incompletos, una_sola, tiempos = 0, 0, 0, []
    por_estrato, primero = Counter(), Counter()
    gestores = set()
    for (par, gestor), lista in sorted(grupos.items()):
        vias = Counter(x["via"] for x in lista)
        repetidas = [v for v, c in vias.items() if c > 1]
        if repetidas:
            errores.append(f"Par {par}, gestor {gestor}: vía repetida ({', '.join(sorted(repetidas))}); revise los consecutivos.")
            continue
        if any(x["incompleto"] for x in lista):
            incompletos += 1
            continue
        if len(lista) == 2 and lista[0]["orden"] is not None and lista[0]["orden"] == lista[1]["orden"]:
            errores.append(f"Par {par}, gestor {gestor}: las dos vías tienen el mismo orden; una debe ser 1 y la otra 2.")
            continue
        if len(lista) == 1:
            una_sola += 1
        else:
            completos += 1
            gestores.add(gestor)
            por_estrato[str(lista[0]["fila"].get("estrato") or "sin estrato")] += 1
            manual = next(x for x in lista if x["via"] == "manual")
            primero["manual_primero" if manual["orden"] == 1 else "asistida_primero"] += 1
        for x in lista:
            f = x["fila"]
            tiempos.append({"tramite_id": f"{par}-{gestor}", "via": x["via"], "minutos": x["minutos"],
                            "flujo": f.get("flujo") or "gestion_interna", "tipo_persona": f.get("tipo_persona"),
                            "observaciones": f.get("observaciones"), "orden": x["orden"], "gestor": gestor, "par": par,
                            "estrato": f.get("estrato")})
    resumen = {"pares_completos": completos, "pares_incompletos": incompletos, "pares_con_una_sola_via": una_sola,
               "gestores": len(gestores), "por_estrato": dict(sorted(por_estrato.items())),
               "orden": {"manual_primero": primero["manual_primero"], "asistida_primero": primero["asistida_primero"]}}
    return {"tiempos": tiempos, "resumen": resumen, "errores": errores}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("entrada")
    ap.add_argument("--hoja", default="Tiempos_detalle")
    ap.add_argument("--salida", default=None)
    ap.add_argument("--conservar-detalle", action="store_true",
                    help="deja la hoja de detalle en la copia (por defecto se descarta: puede traer horas del día)")
    args = ap.parse_args(argv)
    salida = args.salida or os.path.splitext(args.entrada)[0] + "_con_tiempos.xlsx"
    if os.path.abspath(salida) == os.path.abspath(args.entrada):
        print("La salida no puede ser el mismo libro de entrada: se escribe una copia.", file=sys.stderr)
        return 2

    from openpyxl import load_workbook
    valores = load_workbook(args.entrada, data_only=True)
    if args.hoja not in valores.sheetnames:
        print(f"El libro no tiene la hoja «{args.hoja}».", file=sys.stderr)
        return 2
    filas = list(valores[args.hoja].iter_rows(values_only=True))
    cabecera = [str(c) if c is not None else "" for c in filas[0]] if filas else []
    registros = [dict(zip(cabecera, f)) for f in filas[1:]]
    r = preparar(normalizar_filas(registros))
    if r["errores"]:
        print("No se escribió nada. Corrija esto en el registro detallado:", file=sys.stderr)
        for e in r["errores"]:
            print(" -", e, file=sys.stderr)
        return 2

    con_horas = [c for c in cabecera if MARCAS_DE_HORA & set(normalizar_nombre(c).split("_"))]
    libro = load_workbook(args.entrada)
    if not args.conservar_detalle:
        del libro[args.hoja]
        if con_horas:
            print("Aviso: la hoja «" + args.hoja + "» tiene columnas de hora o de interrupciones (" + ", ".join(con_horas) +
                  "). No se copió a la salida. Si ya no las necesita, bórrelas también del libro original.", file=sys.stderr)
    elif con_horas:
        print("Aviso: se conservó la hoja de detalle y trae columnas de hora (" + ", ".join(con_horas) +
              "): no comparta esa copia.", file=sys.stderr)
    if "Tiempos" in libro.sheetnames:
        del libro["Tiempos"]
    hoja = libro.create_sheet("Tiempos")
    hoja.append(COLUMNAS_TIEMPOS)
    for f in r["tiempos"]:
        hoja.append([f.get(c) for c in COLUMNAS_TIEMPOS])
    libro.save(salida)
    s = r["resumen"]
    print(f"Hoja «Tiempos» escrita en {salida}")
    print(f"Pares completos: {s['pares_completos']} | incompletos (fuera del análisis): {s['pares_incompletos']} | "
          f"con una sola vía: {s['pares_con_una_sola_via']} | gestores: {s['gestores']}")
    print(f"Orden: manual primero en {s['orden']['manual_primero']}, asistida primero en {s['orden']['asistida_primero']}")
    if s["por_estrato"]:
        print("Pares por estrato: " + ", ".join(f"{k}: {v}" for k, v in s["por_estrato"].items()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
