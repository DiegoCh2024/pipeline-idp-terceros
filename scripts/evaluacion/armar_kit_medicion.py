# -*- coding: utf-8 -*-
"""
Arma el kit de la medición de tiempos, vía manual frente a vía asistida (M4-c del plan de trabajo).

Con una semilla registrada genera, con el generador de documentos sintéticos actual (texto plano):
  1_documentos/PAR-NN_Ex/gemelo_a|gemelo_b/   los PDF de cada trámite (RUT; más banco; más cámara según el estrato)
  3_hoja_de_captura.xlsx                      la plantilla del repositorio más Leeme, Asignacion, Tiempos_detalle (ya con las 80
                                              filas, solo faltan los tiempos), Secciones_manual y Ficha_proveedor_exento
  4_verdad_y_manifiesto/                      verdad de cada tercero, manifiesto SHA-256 y los NIT para buscar en la copia de calidad
  5_hojas_de_asignacion/                      una hoja imprimible por sesión, sin espacio para nombres
  registro_del_kit.json                       semilla, fecha, vigencia y conteos

Diseño (docs/protocolo-medicion-tiempos.md):
  - 4 estratos principales (E1 natural con RUT; E2 natural con RUT y banco; E3 jurídica con 1 o 2 personas relacionadas; E4 jurídica
    con 4 o más), 10 pares por estrato, en 10 sesiones de 4 pares (uno por estrato);
  - en cada sesión, dos pares con la vía manual primero (MA) y dos con la asistida primero (AM); en cada estrato, cinco y cinco;
    el gemelo que va por la vía manual se reparte por igual;
  - el código de sesión (S01…S10) no identifica a nadie: el gestor lo saca al azar al empezar y nadie anota quién recibió cuál;
  - códigos de tercero únicos en todo el kit (MED-001…) y ningún NIT del piloto ni de la familiarización.

Los documentos fechan la cámara y la certificación hasta 20 días antes de la generación, y el prototipo las rechaza a los 30: sirven
10 días. El RUT se fecha como máximo 19 días antes, porque la plataforma rechaza la fecha de un RUT de más de 30 días. Todo es
sintético: las hojas no traen ningún dato real.

Uso:
    python scripts/evaluacion/armar_kit_medicion.py SALIDA [--semilla 3101] [--hoy AAAA-MM-DD] [--excluir-nits CSV ...]
        [--gestores 4]    # una sola sesión por gestor
No sobrescribe una carpeta que ya tiene archivos.
"""
import argparse
import csv
import hashlib
import importlib.util
import json
import os
import random
import sys
import tempfile
from datetime import datetime, timedelta

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.join(RAIZ, "src"))
sys.path.insert(0, os.path.join(RAIZ, "scripts"))

ESTRATOS = ("E1", "E2", "E3", "E4")
DOCUMENTOS = {"E1": ("RUT",), "E2": ("RUT", "BANCO"), "E3": ("RUT", "CAMARA", "BANCO"), "E4": ("RUT", "CAMARA", "BANCO")}
# Documentos del piloto y de la familiarización (semilla, tipo, cantidad), para no reutilizar ningún NIT
PILOTO = ((101, "juridica", 40), (102, "natural", 10), (201, "juridica", 2), (202, "natural", 1))
# Patrones de secuencia por estrato (M = manual primero, A = asistida primero), en parejas complementarias: cada pareja de sesiones
# deja un M y un A en cada estrato, y cada sesión tiene dos de cada una
PATRONES = (("M", "M", "A", "A"), ("M", "A", "M", "A"), ("M", "A", "A", "M"))
VIGENCIA_DIAS = 10
# La plataforma (ambiente de calidad) rechaza la fecha de un RUT de más de 30 días: en la carga técnica del 14 y 15 de noviembre de
# 2026 aceptó los de hasta 29 días y rechazó los de 32 o más. El generador fecha el RUT hasta 60 días atrás, así que el kit la
# acota para que el último día de vigencia ningún RUT pase de 29 días.
EDAD_MAXIMA_RUT_EN_LA_PLATAFORMA = 29
EDAD_MAXIMA_RUT_AL_GENERAR = EDAD_MAXIMA_RUT_EN_LA_PLATAFORMA - VIGENCIA_DIAS


def _gen():
    import generar_documentos_sinteticos as gen
    return gen


def _tercero(gen, rng, indice, hoy, tipo):
    """Un tercero del generador, con la fecha del RUT acotada a lo que acepta la plataforma durante la vigencia del kit."""
    t = gen.crear_tercero(rng, indice, hoy, tipo)
    edad = (hoy - t["fecha_rut"]).days
    t["fecha_rut"] = hoy - timedelta(days=edad % (EDAD_MAXIMA_RUT_AL_GENERAR + 1))
    return t


def leer_nits(rutas):
    """Los NIT de uno o varios archivos `nits_a_verificar.csv` de kits anteriores (una columna `nit`)."""
    nits = set()
    for ruta in rutas:
        with open(ruta, encoding="utf-8", newline="") as f:
            nits |= {fila["nit"].strip() for fila in csv.DictReader(f) if (fila.get("nit") or "").strip()}
    return nits


def _personas(t):
    return len(t["representantes"]) + len(t["socios"])


# ---------------------------------------------------------------------------------------------
# Asignación
# ---------------------------------------------------------------------------------------------

def asignar(semilla, n_sesiones=10):
    """Pares, sesiones y posiciones. No usa documentos: solo el sorteo balanceado."""
    if n_sesiones % 2:
        raise ValueError("El número de sesiones debe ser par para balancear MA y AM en cada estrato.")
    rng = random.Random(f"asignar-{semilla}")
    pares = []
    for e in ESTRATOS:
        gemelos = ["a"] * (n_sesiones // 2) + ["b"] * (n_sesiones // 2)
        rng.shuffle(gemelos)
        for g in gemelos:
            pares.append({"par": f"PAR-{len(pares) + 1:02d}", "estrato": e, "gemelo_manual": g})
    tipos = list(PATRONES)
    rng.shuffle(tipos)
    filas = []
    for j in range(n_sesiones // 2):
        patron = tipos[j % len(tipos)]
        filas += [patron, tuple("A" if x == "M" else "M" for x in patron)]
    rng.shuffle(filas)
    por_estrato = {}
    for e in ESTRATOS:
        ids = [p["par"] for p in pares if p["estrato"] == e]
        rng.shuffle(ids)
        por_estrato[e] = ids
    gemelo_manual = {p["par"]: p["gemelo_manual"] for p in pares}
    sesiones = []
    for k in range(n_sesiones):
        items = []
        for i, e in enumerate(ESTRATOS):
            par = por_estrato[e][k]
            secuencia = "MA" if filas[k][i] == "M" else "AM"
            manual = gemelo_manual[par]
            asistido = "b" if manual == "a" else "a"
            primera, segunda = ("manual", "asistida") if secuencia == "MA" else ("asistida", "manual")
            gem = {"manual": manual, "asistida": asistido}
            items.append({"par": par, "estrato": e, "secuencia": secuencia, "primera_via": primera, "segunda_via": segunda,
                          "gemelo_primera_via": gem[primera], "gemelo_segunda_via": gem[segunda]})
        rng.shuffle(items)
        for posicion, item in enumerate(items, start=1):
            item["posicion"] = posicion
        sesiones.append({"codigo": f"S{k + 1:02d}", "pares": items})
    return {"pares": pares, "sesiones": sesiones}


def asignar_por_gestor(semilla, n_gestores=4, pares_por_estrato=10):
    """Una sola sesión por gestor (S01…), con pares_por_estrato × 4 / n_gestores pares cada una.

    Cada sesión trae 2 o 3 pares de cada estrato (las de 3 rotan entre sesiones para que cada estrato sume pares_por_estrato),
    la mitad de sus pares con la vía manual primero y la otra mitad con la asistida primero, y en cada estrato también la
    mitad y la mitad, con el gemelo de cada vía repartido por igual. Pensada para 4 gestores y 10 pares por estrato."""
    total = pares_por_estrato * len(ESTRATOS)
    if total % n_gestores or (total // n_gestores) % 2 or pares_por_estrato % 2:
        raise ValueError("Con esos números no se pueden balancear las vías por sesión y por estrato.")
    por_sesion = total // n_gestores
    base, extra = divmod(pares_por_estrato, n_gestores)            # 10 pares, 4 gestores: 2 por sesión y 2 sesiones con uno más
    rng = random.Random(f"asignar-por-gestor-{semilla}")

    # Cuántos pares de cada estrato van a cada sesión (filas: sesiones; columnas: estratos), con las filas sumando por_sesion
    for _ in range(10000):
        conteo = []
        columnas_con_extra = {e: 0 for e in ESTRATOS}
        for _s in range(n_gestores):
            elegibles = [e for e in ESTRATOS if columnas_con_extra[e] < extra]
            rng.shuffle(elegibles)
            con_extra = set(elegibles[: por_sesion - base * len(ESTRATOS)])
            for e in con_extra:
                columnas_con_extra[e] += 1
            conteo.append({e: base + (1 if e in con_extra else 0) for e in ESTRATOS})
        if all(sum(c.values()) == por_sesion for c in conteo) and all(v == extra for v in columnas_con_extra.values()):
            break
    else:
        raise RuntimeError("No se encontró un reparto de estratos por sesión.")

    # Cuántos de esos pares empiezan por la vía manual: la mitad en cada sesión y en cada estrato. En una celda impar, el par
    # sobrante va a una vía u otra de modo que filas y columnas sumen la mitad.
    for _ in range(10000):
        manual_primero = []
        for c in conteo:
            fila = {e: n // 2 for e, n in c.items()}
            impares = [e for e, n in c.items() if n % 2]
            rng.shuffle(impares)
            for e in impares[: len(impares) // 2]:
                fila[e] += 1
            manual_primero.append(fila)
        if all(sum(f[e] for f in manual_primero) == pares_por_estrato // 2 for e in ESTRATOS):
            break
    else:
        raise RuntimeError("No se encontró un reparto balanceado del orden de las vías.")

    pares, ids = [], {}
    for e in ESTRATOS:
        gemelos = ["a"] * (pares_por_estrato // 2) + ["b"] * (pares_por_estrato // 2)
        rng.shuffle(gemelos)
        ids[e] = []
        for g in gemelos:
            pares.append({"par": f"PAR-{len(pares) + 1:02d}", "estrato": e, "gemelo_manual": g})
            ids[e].append(pares[-1]["par"])
        rng.shuffle(ids[e])
    gemelo_manual = {p["par"]: p["gemelo_manual"] for p in pares}

    sesiones = []
    for k in range(n_gestores):
        items = []
        for e in ESTRATOS:
            secuencias = ["MA"] * manual_primero[k][e] + ["AM"] * (conteo[k][e] - manual_primero[k][e])
            rng.shuffle(secuencias)
            for secuencia in secuencias:
                par = ids[e].pop()
                manual = gemelo_manual[par]
                asistido = "b" if manual == "a" else "a"
                primera, segunda = ("manual", "asistida") if secuencia == "MA" else ("asistida", "manual")
                gem = {"manual": manual, "asistida": asistido}
                items.append({"par": par, "estrato": e, "secuencia": secuencia, "primera_via": primera, "segunda_via": segunda,
                              "gemelo_primera_via": gem[primera], "gemelo_segunda_via": gem[segunda]})
        rng.shuffle(items)
        for posicion, item in enumerate(items, start=1):
            item["posicion"] = posicion
        sesiones.append({"codigo": f"S{k + 1:02d}", "pares": items})
    return {"pares": pares, "sesiones": sesiones}


# ---------------------------------------------------------------------------------------------
# Terceros
# ---------------------------------------------------------------------------------------------

def nit_del_piloto(hoy):
    """NIT de los documentos del piloto y de la familiarización, regenerados desde sus semillas (en una carpeta temporal)."""
    gen = _gen()
    nits = set()
    for semilla, tipo, cantidad in PILOTO:
        with tempfile.TemporaryDirectory(prefix="piloto_") as carpeta:
            nits |= {v["nit"] for v in gen.generar(semilla, cantidad, carpeta, hoy=hoy, tipo=tipo)}
    return nits


def elegir_terceros(semilla, hoy, n_pares, excluidos_nit=frozenset()):
    """{estrato: [(gemelo_a, gemelo_b), ...]} con n_pares por estrato. Los gemelos de E3 y E4 tienen un número de personas
    relacionadas igual o contiguo. Ningún NIT excluido ni repetido."""
    gen = _gen()
    rng = random.Random(f"terceros-{semilla}")
    vistos = set(excluidos_nit)
    naturales, pocas, muchas = [], [], []
    indice = 0
    while len(naturales) < 4 * n_pares or len(pocas) < 2 * n_pares or len(muchas) < 2 * n_pares:
        indice += 1
        if indice > 50000:
            raise RuntimeError("No se pudieron reunir terceros suficientes para los cuatro estratos.")
        if len(naturales) < 4 * n_pares:
            t = _tercero(gen, rng, indice, hoy, "natural")
            if t["nit"] not in vistos:
                vistos.add(t["nit"])
                naturales.append(t)
        if len(pocas) < 2 * n_pares or len(muchas) < 2 * n_pares:
            t = _tercero(gen, rng, indice, hoy, "juridica")
            if t["nit"] in vistos:
                continue
            p = _personas(t)
            if p in (1, 2) and len(pocas) < 2 * n_pares:
                vistos.add(t["nit"])
                pocas.append(t)
            elif p >= 4 and len(muchas) < 2 * n_pares:
                vistos.add(t["nit"])
                muchas.append(t)

    def en_pares(lista, ordenar):
        lista = sorted(lista, key=_personas) if ordenar else list(lista)
        pares = [(lista[i], lista[i + 1]) for i in range(0, len(lista), 2)]
        rng.shuffle(pares)
        return pares

    return {"E1": en_pares(naturales[: 2 * n_pares], False), "E2": en_pares(naturales[2 * n_pares:], False),
            "E3": en_pares(pocas, True), "E4": en_pares(muchas, True)}


# ---------------------------------------------------------------------------------------------
# Armado
# ---------------------------------------------------------------------------------------------

def _sha256(ruta):
    with open(ruta, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def verdad_del_kit(gen, t):
    """La verdad del generador más lo que los documentos escriben y esa verdad no trae (D-7 del protocolo de medición):
    la matrícula del certificado de cámara, la cámara emisora como la ciudad que la identifica (regla de escritura de
    docs/protocolo-evaluacion.md) y la identificación del titular tal como la escribe la certificación (a veces con el DV)."""
    v = gen.verdad_de(t)
    v["matricula"] = t["matricula"]
    v["camara_emisora"] = t["ciudad"].split(",")[0]
    con_dv = t["tipo_id_titular"] == "NIT" and t["id_con_dv_en_banco"]
    v["id_titular_en_certificacion"] = t["id_titular"] + (t["dv"] if con_dv else "")
    return v


def _escribir_documentos(salida, asign, pares_terceros, hoy, semilla):
    gen = _gen()
    rng = random.Random(f"documentos-{semilla}")
    codigos, verdad, manifiesto = {}, {}, []
    por_estrato = {e: iter(pares_terceros[e]) for e in ESTRATOS}
    contador = 0
    for p in asign["pares"]:
        a, b = next(por_estrato[p["estrato"]])
        for gemelo, t in (("a", a), ("b", b)):
            contador += 1
            t["codigo"] = f"MED-{contador:03d}"
            carpeta = os.path.join(salida, "1_documentos", f"{p['par']}_{p['estrato']}", f"gemelo_{gemelo}")
            os.makedirs(carpeta)
            docs = DOCUMENTOS[p["estrato"]]
            if "RUT" in docs:
                gen.escribir_pdf(gen.paginas_rut(t, hoy), os.path.join(carpeta, f"{t['codigo']}_RUT.pdf"), "RUT sintético")
            if "CAMARA" in docs:
                gen.escribir_pdf(gen.paginas_camara(t, hoy, rng), os.path.join(carpeta, f"{t['codigo']}_CAMARA.pdf"),
                                 "Certificado sintético")
            if "BANCO" in docs:
                gen.escribir_pdf(gen.paginas_certificacion(t, hoy), os.path.join(carpeta, f"{t['codigo']}_BANCO.pdf"),
                                 "Certificación sintética")
            codigos[(p["par"], gemelo)] = t
            verdad[t["codigo"]] = verdad_del_kit(gen, t)
            for doc in docs:
                ruta = os.path.join(carpeta, f"{t['codigo']}_{doc}.pdf")
                manifiesto.append({"archivo": os.path.relpath(ruta, salida).replace(os.sep, "/"), "sha256": _sha256(ruta),
                                   "par": p["par"], "estrato": p["estrato"], "gemelo": gemelo, "codigo": t["codigo"]})
    manifiesto.sort(key=lambda f: f["archivo"])
    return codigos, verdad, manifiesto


def _cargar_oe4():
    spec = importlib.util.spec_from_file_location("evaluar_oe4_kit", os.path.join(RAIZ, "scripts", "evaluar_oe4.py"))
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


COLUMNAS_DETALLE = ["par", "codigo_sesion", "estrato", "gemelo", "via", "numero_sesion", "posicion_en_sesion", "orden",
                    "vuelta_1_min", "vuelta_2_min", "vuelta_3_min", "vuelta_4_min", "vuelta_5_min", "vuelta_6_min",
                    "interrupciones_min", "causa_interrupcion", "tiempo_total_min", "tiempo_activo_min", "incompleto_si_no",
                    "observaciones"]
COLUMNAS_SECCIONES = ["par", "codigo_sesion", "estrato", "gemelo", "via", "orden_registro", "seccion", "segundos", "minutos",
                      "con_soporte_documental"]


def _leeme(hoy, valido_hasta, semilla, asign=None):
    n = len(asign["sesiones"]) if asign else 10
    tramites = 2 * len(asign["sesiones"][0]["pares"]) if asign else 8
    lineas = [
        "MEDICIÓN DE TIEMPOS, vía manual frente a vía asistida. Documentos sintéticos del generador actual (texto plano).",
        f"Semilla del kit: {semilla}. Generado el {hoy:%Y-%m-%d}; válido hasta el {valido_hasta:%Y-%m-%d} (la cámara y la certificación "
        "tienen hasta 20 días al generarse y el prototipo las rechaza a los 30: medir dentro de los 10 días siguientes).",
        f"El RUT tiene como máximo {EDAD_MAXIMA_RUT_AL_GENERAR} días al generarse: la plataforma rechaza la fecha de un RUT de más de 30 días.",
        "Evitar los últimos siete días del mes: ahí se concentra la carga de gestión interna y la presión del cierre alteraría los tiempos.",
        "En Parametros, fecha_referencia = la fecha de la sesión.",
        "Antes de cargar en calidad: buscar cada NIT de 4_verdad_y_manifiesto/nits_a_verificar.csv en la copia del maestro; ninguno debe existir.",
        "Los documentos son sintéticos y tienen una leyenda de «sin valor legal» al pie. Con texto plano, el tiempo manual puede salir menor que el real.",
        f"codigo_sesion (S01 a S{n:02d}): lo saca el gestor al azar al empezar y solo une sus trámites de esa sesión. Nadie anota quién recibió cuál.",
        "Ninguna hoja lleva nombres, cargos ni horas del día: solo duraciones en minutos.",
        "Tiempos_detalle ya trae una fila por trámite, con el par, el gemelo, la vía y el orden (1 si esa vía se hace primero, 2 si segundo). "
        "Solo se llenan los tiempos y las observaciones.",
        "Los tiempos salen únicamente del cronómetro y de los apuntes manuscritos: ningún tiempo se corrige por cálculo.",
        "Vía manual: una vuelta por sección del formulario, y la carga de documentos como vuelta propia. Vía asistida: tiempo total y, si es "
        "posible, la vuelta al terminar la extracción.",
        "Antes de detener el cronómetro, el observador comprueba que el formulario coincida con los documentos. Si falta algo, "
        "el trámite se marca incompleto (incompleto_si_no = sí) y no entra al análisis.",
        "Un par que se aparte de la asignación o que deba excluirse se anota en observaciones con la palabra «excluido» y el motivo.",
        "Secciones sin soporte documental: ver la hoja Ficha_proveedor_exento. Se hace igual en todos los trámites y se reporta aparte.",
        f"Dejar al menos cinco minutos entre los dos trámites de un par. Sesiones de {tramites} trámites.",
        "Al terminar: python scripts/evaluacion/preparar_tiempos.py, luego analizar_tiempos.py. No compartir el libro con las horas o los apuntes.",
    ]
    if tramites > 8:
        lineas.append(f"Una sola sesión de {tramites} trámites por gestor: más que los 8 del protocolo, por la disponibilidad de los "
                      "gestores. Hacer una pausa de 15 minutos después del par en la posición {mitad} (marcada como PAUSA en la hoja "
                      "de asignación) y anotarla; la posición del trámite en la sesión permite ver el efecto de la fatiga. Es una "
                      "desviación del protocolo y se declara.".replace("{mitad}", str(tramites // 4)))
    return lineas


def _hoja_con_encabezado(wb, titulo, columnas, indice=None, ancho=18):
    from openpyxl.styles import Font, PatternFill
    ws = wb.create_sheet(titulo, indice) if indice is not None else wb.create_sheet(titulo)
    ws.append(columnas)
    for celda in ws[1]:
        celda.font = Font(bold=True)
        celda.fill = PatternFill("solid", fgColor="DDDDDD")
        ws.column_dimensions[celda.column_letter].width = ancho
    return ws


def _hoja_de_captura(ruta, asign, codigos, hoy, valido_hasta, semilla):
    from openpyxl import load_workbook
    from openpyxl.styles import Alignment
    _cargar_oe4().crear_plantilla(ruta)
    wb = load_workbook(ruta)
    ws = _hoja_con_encabezado(wb, "Leeme", ["Instrucciones"], 0, 140)
    for linea in _leeme(hoy, valido_hasta, semilla, asign):
        ws.append([linea])
        ws.cell(ws.max_row, 1).alignment = Alignment(wrap_text=True)
    ws = _hoja_con_encabezado(wb, "Asignacion", ["codigo_sesion", "posicion_del_par", "par", "estrato", "secuencia", "primera_via",
                                                 "gemelo_primera_via", "segunda_via", "gemelo_segunda_via", "documentos",
                                                 "personas_relacionadas_a", "personas_relacionadas_b"], 1)
    detalle = _hoja_con_encabezado(wb, "Tiempos_detalle", COLUMNAS_DETALLE, 2)
    for s in asign["sesiones"]:
        posicion_tramite = 0
        for p in sorted(s["pares"], key=lambda x: x["posicion"]):
            ta, tb = codigos[(p["par"], "a")], codigos[(p["par"], "b")]
            con_personas = p["estrato"] in ("E3", "E4")
            ws.append([s["codigo"], p["posicion"], p["par"], p["estrato"], p["secuencia"], p["primera_via"], p["gemelo_primera_via"],
                       p["segunda_via"], p["gemelo_segunda_via"], " + ".join(DOCUMENTOS[p["estrato"]]),
                       _personas(ta) if con_personas else "no aplica", _personas(tb) if con_personas else "no aplica"])
            for orden, (via, gemelo) in enumerate(((p["primera_via"], p["gemelo_primera_via"]),
                                                   (p["segunda_via"], p["gemelo_segunda_via"])), start=1):
                posicion_tramite += 1
                fila = {c: None for c in COLUMNAS_DETALLE}
                fila.update({"par": p["par"], "codigo_sesion": s["codigo"], "estrato": p["estrato"], "gemelo": gemelo, "via": via,
                             "posicion_en_sesion": posicion_tramite, "orden": orden})
                detalle.append([fila[c] for c in COLUMNAS_DETALLE])
    _hoja_con_encabezado(wb, "Secciones_manual", COLUMNAS_SECCIONES, 3)
    ws = _hoja_con_encabezado(wb, "Ficha_proveedor_exento", ["seccion_sin_soporte_documental", "que_se_registra"], 4, 50)
    regla = "Valores en 0, «sin información» y la opción «diligenciada por gestor» marcada, como en la operación para el proveedor exento"
    for seccion in ("Información financiera", "Activos virtuales", "Persona expuesta políticamente (PEP)", "Persona de contacto",
                    "Certificado de medidas contra el lavado de activos", "Origen y destino de fondos",
                    "Declaración de veracidad y autorización de datos"):
        ws.append([seccion, regla])
    ws.append(["Trámite completo", "Todos los representantes y todas las secciones que traen los documentos; en socios, accionistas "
               "o beneficiarios finales se registra al representante legal, como hoy"])
    wb["Parametros"]["B2"] = None
    wb.save(ruta)


def _hojas_html(ruta, asign, codigos):
    filas = []
    for s in asign["sesiones"]:
        cuerpo = []
        mitad = len(s["pares"]) // 2 if len(s["pares"]) > 4 else None
        for p in sorted(s["pares"], key=lambda x: x["posicion"]):
            carpeta = f"1_documentos/{p['par']}_{p['estrato']}"
            cuerpo.append(
                "<tr><td>%d</td><td>%s</td><td>%s</td><td>%s</td><td>%s (gemelo %s)</td><td>%s (gemelo %s)</td><td>%s</td></tr>"
                % (p["posicion"], p["par"], p["estrato"], p["secuencia"], p["primera_via"], p["gemelo_primera_via"], p["segunda_via"],
                   p["gemelo_segunda_via"], carpeta))
            if p["posicion"] == mitad:
                cuerpo.append('<tr><td colspan="7" style="text-align:center;font-weight:bold">PAUSA de 15 minutos '
                              '(anotarla en observaciones)</td></tr>')
        filas.append('<div class="sesion"><h2>Sesión %s</h2><table><tr><th>Posición</th><th>Par</th><th>Estrato</th><th>Secuencia</th>'
                     "<th>Primera vía</th><th>Segunda vía</th><th>Carpeta de documentos</th></tr>%s</table>"
                     "<p>Cronómetro: tiempo activo de cada trámite. Pausa de cinco minutos entre los dos trámites de un par.</p></div>"
                     % (s["codigo"], "".join(cuerpo)))
    html = ("<!doctype html><html lang=\"es\"><head><meta charset=\"utf-8\"><title>Hojas de asignación</title><style>"
            "body{font-family:sans-serif}table{border-collapse:collapse}td,th{border:1px solid #444;padding:6px 10px}"
            ".sesion{margin-bottom:2em}@media print{.sesion{page-break-after:always}}</style></head><body>%s</body></html>"
            % "".join(filas))
    with open(ruta, "w", encoding="utf-8") as f:
        f.write(html)


def armar(salida, semilla, hoy, n_sesiones=10, excluidos_nit=None, excluidos_adicionales=frozenset(), gestores=None):
    """Escribe el kit completo en `salida` (que no debe tener archivos) y devuelve su registro.

    `excluidos_adicionales`: NIT de kits anteriores que ya se cargaron en el ambiente de calidad; se suman a los del piloto.
    `gestores`: con un número, una sola sesión por gestor (asignar_por_gestor) en lugar de n_sesiones sesiones de 4 pares; los
    pares por estrato siguen siendo n_sesiones."""
    if os.path.exists(salida) and os.listdir(salida):
        raise FileExistsError(f"{salida} ya tiene archivos: el kit no se sobrescribe.")
    os.makedirs(salida, exist_ok=True)
    excluidos = (nit_del_piloto(hoy) if excluidos_nit is None else set(excluidos_nit)) | set(excluidos_adicionales)
    asign = asignar_por_gestor(semilla, gestores, n_sesiones) if gestores else asignar(semilla, n_sesiones)
    pares_terceros = elegir_terceros(semilla, hoy, n_sesiones, frozenset(excluidos))
    codigos, verdad, manifiesto = _escribir_documentos(salida, asign, pares_terceros, hoy, semilla)
    valido_hasta = hoy + timedelta(days=VIGENCIA_DIAS)

    carpeta = os.path.join(salida, "4_verdad_y_manifiesto")
    os.makedirs(carpeta)
    with open(os.path.join(carpeta, "verdad_kit.json"), "w", encoding="utf-8") as f:
        json.dump(verdad, f, ensure_ascii=False, indent=1, default=str)
    with open(os.path.join(carpeta, "manifiesto_sha256.csv"), "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["archivo", "sha256", "par", "estrato", "gemelo", "codigo"])
        w.writeheader()
        w.writerows(manifiesto)
    with open(os.path.join(carpeta, "nits_a_verificar.csv"), "w", encoding="utf-8", newline="") as f:
        f.write("nit\n" + "\n".join(sorted(v["nit"] for v in verdad.values())) + "\n")

    _hoja_de_captura(os.path.join(salida, "3_hoja_de_captura.xlsx"), asign, codigos, hoy, valido_hasta, semilla)
    os.makedirs(os.path.join(salida, "5_hojas_de_asignacion"))
    _hojas_html(os.path.join(salida, "5_hojas_de_asignacion", "hojas_de_asignacion.html"), asign, codigos)

    registro = {"semilla": semilla, "fecha_generacion": f"{hoy:%Y-%m-%d}", "valido_hasta": f"{valido_hasta:%Y-%m-%d}",
                "pares": len(asign["pares"]), "sesiones": len(asign["sesiones"]), "terceros": len(verdad),
                "archivos": len(manifiesto), "nit_excluidos": len(excluidos),
                "excluye_semillas": [s for s, _, _ in PILOTO] if excluidos_nit is None else "indicados por quien llama",
                "nit_de_kits_anteriores_excluidos": len(set(excluidos_adicionales)),
                "edad_maxima_del_rut_al_generar_dias": EDAD_MAXIMA_RUT_AL_GENERAR}
    with open(os.path.join(salida, "registro_del_kit.json"), "w", encoding="utf-8") as f:
        json.dump(registro, f, ensure_ascii=False, indent=1)
    return registro


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("salida")
    ap.add_argument("--semilla", type=int, default=3101)
    ap.add_argument("--hoy", default=None, help="AAAA-MM-DD; por defecto, hoy")
    ap.add_argument("--gestores", type=int, default=None,
                    help="una sola sesión por gestor (por ejemplo 4: cuatro sesiones de 10 pares) en vez de 10 sesiones de 4 pares")
    ap.add_argument("--excluir-nits", nargs="*", default=[], metavar="CSV",
                    help="nits_a_verificar.csv de kits anteriores ya cargados en calidad: ninguno de sus NIT se repite")
    args = ap.parse_args(argv)
    hoy = datetime.strptime(args.hoy, "%Y-%m-%d") if args.hoy else datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    try:
        r = armar(args.salida, args.semilla, hoy, excluidos_adicionales=frozenset(leer_nits(args.excluir_nits)),
                  gestores=args.gestores)
    except FileExistsError as e:
        print(e, file=sys.stderr)
        return 2
    print(f"Kit escrito en {args.salida}")
    print(f"Pares: {r['pares']} | sesiones: {r['sesiones']} | terceros: {r['terceros']} | archivos: {r['archivos']}")
    print(f"Generado el {r['fecha_generacion']}; válido hasta el {r['valido_hasta']}. Evitar los últimos siete días del mes.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
