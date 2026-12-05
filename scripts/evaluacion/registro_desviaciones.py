# -*- coding: utf-8 -*-
"""
Registro de desviaciones, análisis según su origen y estado de cada criterio (revisión de la asesora, R01; comentarios 73, 84 y 85).

Escribe docs/medicion-2026-11-16-desviaciones.md con las tres tablas del bloque B11 del plan de correcciones:
  - Tabla R01, registro de desviaciones: fecha, motivo, efecto potencial y el análisis de sensibilidad que lo examina;
  - Tabla R01-a, análisis según su origen: previstos antes de medir, modificados después de medir los tiempos y post hoc;
  - Tabla R01-b, estado de cada criterio.
Las fechas salen del historial de git (la primera vez que el registro aparece en el repositorio: commit y fecha) y las cifras de los
archivos de resultados/; ninguna se escribe a mano. Lo que no tiene registro en el repositorio queda «sin fecha registrada».

Uso:
    python scripts/evaluacion/registro_desviaciones.py [--salida docs/medicion-2026-11-16-desviaciones.md]
"""
import argparse
import io
import json
import os
import re
import subprocess
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
MED = os.path.join(RAIZ, "resultados", "medicion_2026-11-16")
SIN_FECHA = "⟦sin fecha registrada⟧"
MESES = ("ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic")
LEEME = "resultados/medicion_2026-11-16/LEEME.md"


def fecha_corta(iso):
    a, m, d = iso.split("-")
    return f"{int(d)}-{MESES[int(m) - 1]}-{a}"


def fecha_de(registro):
    return SIN_FECHA if not registro else f"{fecha_corta(registro[0])} ({registro[1]})"


def primer_commit(argumentos):
    """(fecha, commit) de la primera vez que el historial cumple la consulta de git log, o None."""
    r = subprocess.run(["git", "-C", RAIZ, "log", "--no-textconv", "--reverse", "--format=%ad %h", "--date=short"] + argumentos,
                       capture_output=True, text=True, encoding="utf-8")
    lineas = [x for x in r.stdout.splitlines() if x.strip()]
    return tuple(lineas[0].split()) if lineas else None


def etiqueta(nombre):
    r = subprocess.run(["git", "-C", RAIZ, "log", "-1", "--format=%ad %h", "--date=short", nombre], capture_output=True, text=True)
    return tuple(r.stdout.split()) if r.returncode == 0 and r.stdout.strip() else None


def _json(*partes):
    with io.open(os.path.join(RAIZ, *partes), encoding="utf-8") as f:
        return json.load(f)


def _n(x, dec=2):
    return f"{x:.{dec}f}".replace(".", ",")


def cifras():
    s = _json("resultados", "medicion_2026-11-16", "sensibilidad.json")
    e = _json("resultados", "medicion_2026-11-16", "exactitud_digitacion.json")
    se = _json("resultados", "medicion_2026-11-16", "sensibilidad_exactitud.json")
    cc = _json("resultados", "medicion_2026-11-16", "conciliacion_y_carga.json")
    ov = _json("resultados", "medicion_2026-11-16", "r07_origen_vacios.json")
    cl = _json("resultados", "medicion_2026-11-16", "oe4_clasificacion.json")
    al = _json("resultados", "medicion_2026-11-16", "oe4_alertas.json")
    es = _json("resultados", "escenarios_alerta_aprobacion.json")
    cs = _json("docs", "resultados_sembrados", "casos_sembrados_semilla11.json")["resumen"]
    causales = _json("resultados", "causales_sembradas_v1.json")["por_causal"]
    otro_tipo = causales["Documento de otro tipo"]
    cota = _json("resultados", "medicion_2026-11-16", "cota_plataforma.json")
    with io.open(os.path.join(MED, "oe4_extraccion.md"), encoding="utf-8") as f:
        global_por_fuente = f.read().split("## Global por fuente", 1)[1].split("\n## ", 1)[0]
        m = re.search(r"\| PDF con texto \| \d+ \| (\d+) \| ([\d,]+) \(", global_por_fuente)
    con_error = [x for x in es["escenarios"] if x["id"] not in ("limpio", "lista")]
    # una condición (error, confianza, tipo de persona y medio de pago) se ejecutó en dos grupos con el mismo resultado y se cuenta
    # una vez, como en la Tabla H4 desde el borrador 131 (verificación externa del borrador 130, punto 1)
    distintas = list({(x["nombre"], x["tipo"], x["medio"], x["confianza"]): x for x in reversed(con_error)}.values())
    val = ov["validacion_de_la_segunda_lectura"]
    return {"s": s, "e": e, "se": se, "cc": cc, "ov": ov, "f1_macro": cl["f1_macro"], "f1_extraccion": m.group(2),
            "campos_extraccion": m.group(1), "errores_alto_riesgo": sum(v["errores"] for v in al["por_campo"].values()),
            "combinaciones_con_error": len(con_error),
            "combinaciones_que_se_aprueban": sum(1 for x in con_error if x["decision"].get("aprobacion_automatica")),
            "condiciones_con_error": len(distintas),
            "condiciones_que_se_aprueban": sum(1 for x in distintas if x["decision"].get("aprobacion_automatica")),
            "sembrados": cs, "otro_tipo": otro_tipo, "cota": cota,
            "falsas_alarmas_carga": causales["Trámite limpio (control)"]["detectados"],
            "lector_con_valor": sum(v.get("con_valor", 0) for v in val.values()),
            "lector_presentes": sum(v.get("presente_en_la_segunda_lectura", 0) for v in val.values())}


def tabla_desviaciones(c):
    s, se, cc = c["s"], c["se"], c["cc"]
    ss, c40 = s["sin_sesion"], s["con_los_excluidos_como_cota"]
    reg, ori, exc = se["registrada"], se["regla_original_de_la_ciudad"], se["con_el_par_excluido"]
    conc = cc["conciliacion"]
    e3, e4 = cc["personas_por_estrato"]["E3"], cc["personas_por_estrato"]["E4"]
    signos = s["prueba_de_signos_entre_sesiones"]
    ot = c["otro_tipo"]
    return [
        ("Una sesión de 10 pares por gestor, en lugar de sesiones de cuatro",
         primer_commit(["-S", "gestores", "--", "scripts/evaluacion/armar_kit_medicion.py"]), "Disponibilidad de los gestores",
         "Fatiga; más dependencia dentro de la sesión", "Antes y después de la pausa (sensibilidad.md)"),
        ("Gemelo «a» siempre manual y «b» siempre asistido", primer_commit(["-S", "gemelo «a»", "--", LEEME]),
         "Error de ejecución", "Confunde la vía con el caso",
         f"Carga de los gemelos (conciliacion_y_carga.md): {cc['pares_con_la_misma_carga_sin_caracteres']} de {cc['pares']} pares "
         "con los mismos documentos, campos y personas"),
        ("Documentos del kit 3102 con la hoja y el orden del kit 3104", primer_commit(["-S", "3102", "--", LEEME]),
         "Kit equivocado al cargar", "Cambia el número exacto de personas dentro del estrato",
         f"Conciliación por el NIT (conciliacion_y_carga.md): {conc['formularios_emparejados_por_nit']} de {conc['formularios']} "
         f"formularios; personas por tercero, E3 {e3['minimo']} a {e3['maximo']} y E4 {e4['minimo']} a {e4['maximo']}"),
        ("Sesión en que el gestor dejó de revisar los campos señalados",
         primer_commit(["-S", "excluir_sesion", "--", "scripts/evaluacion/sensibilidad_tiempos.py"]),
         "Instrucción no uniforme en la primera sesión", "Acorta los tiempos asistidos de esa sesión",
         f"Sin esa sesión (sensibilidad.md): {ss['n']} pares, mediana {_n(ss['mediana_diferencia'])} min "
         f"({_n(ss['mediana_diferencia_ic'][0])} a {_n(ss['mediana_diferencia_ic'][1])})"),
        ("Par excluido por secciones de la vía manual sin anotar",
         primer_commit(["-S", "excluidos:", "--", "docs/medicion-2026-11-16-ajustes.yaml"]), "Registro incompleto", "Mínimo",
         f"Con {c40['n']} pares (sensibilidad.md): mediana {_n(c40['mediana_diferencia'])} min "
         f"({_n(c40['mediana_diferencia_ic'][0])} a {_n(c40['mediana_diferencia_ic'][1])}); exactitud con {exc['campos']} campos "
         f"(sensibilidad_exactitud.md): {_n(exc['exactitud'], 3)}"),
        ("Bootstrap por sesión reemplazado por la prueba de signos",
         primer_commit(["-S", "prueba_de_signos", "--", "scripts/evaluacion/sensibilidad_tiempos.py"]),
         "Cuatro sesiones no dan un intervalo fiable (35 remuestreos distintos)", "Ninguno sobre las estimaciones",
         f"Prueba de signos: {signos['a_favor_de_la_asistida']} de {signos['sesiones']} sesiones, p = {_n(signos['p'], 3)}"),
        ("Defecto de la certificación bancaria identificado después de medir y no corregido en la versión evaluada",
         primer_commit(["--", "resultados/causales_sembradas.md"]),
         "Los casos sembrados mostraron que acepta un documento de otro tipo en su casilla; no se evalúa otra versión",
         f"La versión evaluada detecta ese caso en {ot['detectados']} de {ot['casos']} (causales_sembradas_v1.md)",
         "El kit no trae documentos de otro tipo: no afecta sus resultados"),
        ("Ajuste de Holm, regla de decisión global y valores de referencia de la validación funcional",
         primer_commit(["-S", "Holm", "--", "informe/herramientas"]), "Ordenar la lectura antes de evaluar la exactitud",
         "Decisiones informadas por los tiempos ya vistos", "Lectura exploratoria (Tabla R01-b)"),
        ("Meta de 1 a 1,5 minutos registrada junto con el análisis",
         primer_commit(["-S", "meta_asistida_min", "--", "docs/inventario.yaml"]), "Registro tardío",
         "No demuestra que se fijara antes (el inventario la data el 18 de octubre, sin registro anterior en el repositorio)", "—"),
        ("Reglas para leer la hoja de apuntes", primer_commit(["--", "docs/medicion-2026-11-16-ajustes.yaml"]),
         "Escritas tras revisar completitud y legibilidad", "Ninguna cambia un tiempo", "—"),
        ("Lectura de la ciudad de Bogotá ajustada",
         primer_commit(["-S", "ciudad_por_componente", "--", "scripts/evaluacion/evaluar_digitacion_medicion.py"]),
         "La lista de la plataforma y el kit escriben distinto el nombre", "Dos valores distintos pasan a correctos",
         f"Regla original (sensibilidad_exactitud.md): {ori['correctos']} de {ori['campos']} ({_n(ori['exactitud'], 3)}), "
         f"{ori['distintos']} distintos, frente a {reg['correctos']} de {reg['campos']}"),
        ("Dos lecturas del programa de formularios corregidas",
         primer_commit(["--", "scripts/evaluacion/evaluar_digitacion_medicion.py"]), "Defecto del lector", "No cambia la regla",
         f"Auditoría del lector (r07_origen_vacios.md): la segunda lectura encuentra {c['lector_presentes']} de "
         f"{c['lector_con_valor']} valores y {c['ov']['segunda_lectura_con_valor_en_vacios']} en los {c['ov']['vacios_todos']} vacíos"),
    ]


def tabla_origen():
    pc = primer_commit
    previstos = [("Wilcoxon de rangos con signo", pc(["-S", "def wilcoxon_pareado", "--", "scripts"])),
                 ("Intervalo de Wilson", pc(["-S", "def wilson", "--", "scripts/evaluacion/estadistica.py"])),
                 ("F1 ≥ 0,90", pc(["-S", "0.90", "--", "scripts/evaluar_oe4.py"])),
                 ("McNemar y bootstrap por documento", pc(["-S", "McNemar", "--", "scripts"])),
                 ("Diferencia mínima de interés Δ = 2 minutos",
                  pc(["-S", "diferencia_minima_de_interes_min", "--", "docs/inventario.yaml"]))]
    modificados = [("Ajuste de Holm, regla de decisión global y valores de referencia de la validación funcional",
                    pc(["-S", "Holm", "--", "informe/herramientas"])),
                   ("Prueba de signos entre sesiones e intervalo de Hodges-Lehmann",
                    pc(["-S", "prueba_de_signos", "--", "scripts/evaluacion/sensibilidad_tiempos.py"])),
                   ("Meta de la vía asistida de 1 a 1,5 minutos", pc(["-S", "meta_asistida_min", "--", "docs/inventario.yaml"])),
                   ("Lectura descriptiva de McNemar, Wilcoxon y los intervalos (decisión del plan de correcciones)",
                    pc(["-S", "se rotulan como descriptivos", "--", "docs/plan-cierre-brechas.md"]))]
    post_hoc = [("Sin la sesión con la desviación", pc(["-S", "excluir_sesion", "--", "scripts/evaluacion/sensibilidad_tiempos.py"])),
                ("Antes y después de la pausa", pc(["-S", "por_mitad", "--", "scripts/evaluacion/sensibilidad_tiempos.py"])),
                ("Por tipo de persona", pc(["-S", "por_tipo_de_persona", "--", "scripts/evaluacion/sensibilidad_tiempos.py"])),
                ("Ajuste de la ciudad de Bogotá",
                 pc(["-S", "ciudad_por_componente", "--", "scripts/evaluacion/evaluar_digitacion_medicion.py"])),
                ("Conciliación de los kits y carga de los gemelos (R02)", pc(["--", "scripts/evaluacion/conciliacion_y_carga.py"])),
                ("Origen de los vacíos y auditoría del lector (R07)", pc(["--", "scripts/evaluacion/origen_vacios.py"])),
                ("Sensibilidades de la exactitud (R08)", pc(["--", "scripts/evaluacion/sensibilidad_exactitud.py"])),
                ("Pares excluidos como cota inferior (R09)",
                 pc(["-S", "pares_con_excluidos_como_cota", "--", "scripts/evaluacion/sensibilidad_tiempos.py"])),
                ("Escenarios de alerta y de aprobación (R12)", pc(["--", "scripts/evaluacion/escenarios_alerta_aprobacion.py"]))]
    return previstos, modificados, post_hoc


def tabla_criterios(c):
    e, s, cs = c["e"]["g5"], c["s"], c["sembrados"]
    d, sus = s["delta"], s["sus"]
    cota, ot = c["cota"], c["otro_tipo"]
    falsas = cs["falsas_alarmas"] + c["falsas_alarmas_carga"]
    no_detectados = (ot["casos"] - ot["detectados"]) + (cs["casos_parcialmente_detectables"] - cs["parciales_detectados"])
    return [
        ("F1 macro de la clasificación ≥ 0,90", f"Kit: {_n(c['f1_macro'], 3)}, verificación interna (oe4_clasificacion.json)",
         "Verificación interna con las plantillas del generador; sin estimación externa"),
        ("F1 micro de la extracción ≥ 0,90", f"Kit: {c['f1_extraccion']} en {c['campos_extraccion']} campos, verificación interna "
         "(oe4_extraccion.md)", "Verificación interna con las plantillas del generador; sin estimación externa"),
        # el 0,244 es el contraste con el formulario impreso; frente a lo guardado en la plataforma solo hay una cota (punto 2 de la
        # verificación externa del borrador 130)
        ("Diferencia de exactitud con la vía manual no desfavorable",
         f"Frente al formulario impreso: {_n(e['diferencia'], 3)} (IC 95 % {_n(e['diferencia_ic'][0], 3)} a "
         f"{_n(e['diferencia_ic'][1], 3)}) (exactitud_digitacion.json); frente a lo guardado en la plataforma: entre "
         f"{_n(cota['diferencia_minima'], 0)} y {_n(cota['diferencia_maxima'], 3)} (cota_plataforma.json)",
         "Se cumple en el kit, como análisis ingenuo" + (": no es desfavorable en ninguno de los dos extremos de lo guardado"
                                                         if cota["diferencia_minima"] >= 0 else "") + "; "
         + ("el origen de los vacíos no se puede separar con los registros disponibles (R07)"
            if c["ov"]["conclusion"] == "no_se_puede_separar" else f"origen de los vacíos: {c['ov']['conclusion']} (R07)")),
        (f"Límite inferior del IC del tiempo ≥ Δ ({d['delta_min']} minutos)",
         f"{_n(d['limite_inferior_del_intervalo'])} min (sensibilidad.json)", "No se cumple; lectura descriptiva"),
        ("Errores de alto riesgo sin señalar", f"No estimable: {c['errores_alto_riesgo']} errores en el kit (oe4_alertas.json)",
         f"Escenarios (R12): {c['condiciones_que_se_aprueban']} de {c['condiciones_con_error']} condiciones distintas con un "
         f"error se aprueban solas (escenarios_alerta_aprobacion.json; {c['combinaciones_con_error'] - c['condiciones_con_error']} "
         "condición se ejecutó en dos grupos y se cuenta una vez)"),
        # el plan fija «todos detectados, sin falsas alarmas» (punto 4 de la verificación externa del borrador 130)
        ("Controles con casos sembrados",
         f"Paquetes: {cs['defectos_detectables_que_pasaron_como_listo']} de {cs['casos_detectables']} detectables salieron "
         f"listos; {cs['parciales_detectados']} de {cs['casos_parcialmente_detectables']} parciales detectados; "
         f"{cs['indetectables_que_pasaron_como_listo']} de {cs['casos_indetectables_por_diseno']} no detectables salieron listos "
         f"(casos_sembrados_semilla11.json). Carga: {ot['detectados']} de {ot['casos']} documentos de otro tipo detectados "
         f"(causales_sembradas_v1.json). Falsas alarmas: {cs['falsas_alarmas'] + c['falsas_alarmas_carga']}",
         "Se cumple el criterio del plan (todos detectados, sin falsas alarmas)" if not (no_detectados or falsas) else
         f"No se cumple el criterio del plan (todos detectados, sin falsas alarmas): "
         + ("no hubo falsas alarmas, pero " if not falsas else f"hubo {falsas} falsas alarmas, y ")
         + f"no se detectaron {ot['casos'] - ot['detectados']} documentos de otro tipo ni "
         f"{cs['casos_parcialmente_detectables'] - cs['parciales_detectados']} defecto parcialmente detectable"),
        (f"SUS ≥ {sus['referencia']}", f"Media {_n(sus['media'], 1)} (n = {sus['n']}; rango {_n(sus['minimo'], 0)} a "
         f"{_n(sus['maximo'], 0)}) (sensibilidad.json)", "Se cumple, con una traducción no validada"),
        ("Viabilidad: corre de punta a punta", "Demostración de punta a punta en Colab con un trámite del kit "
         "(demostracion_colab_2026-11-30.md)", "Se cumple en Colab; sin integración con la plataforma"),
    ]


def informe_md(c):
    t = ["# Medición del 16 de noviembre de 2026: desviaciones, análisis según su origen y estado de cada criterio", "",
         "Generado por scripts/evaluacion/registro_desviaciones.py (revisión de la asesora, R01). La fecha es la primera vez que el "
         "registro aparece en el repositorio (commit); lo que no tiene registro queda «sin fecha registrada». Las cifras salen de "
         "resultados/.", "",
         "## Tabla R01. Registro de desviaciones", "",
         "| Desviación o decisión | Fecha (commit) | Motivo | Efecto potencial | Sensibilidad |", "|---|---|---|---|---|"]
    for desv, reg, motivo, efecto, sens in tabla_desviaciones(c):
        t.append(f"| {desv} | {fecha_de(reg)} | {motivo} | {efecto} | {sens} |")
    previstos, modificados, post_hoc = tabla_origen()
    t += ["", "## Tabla R01-a. Análisis según su origen", "",
          "La medición de tiempos fue el 16-nov-2026; la regla de la exactitud se registró antes de comparar (docs/medicion-2026-11-16-"
          f"exactitud.md, {fecha_de(primer_commit(['--', 'docs/medicion-2026-11-16-exactitud.md']))}).", "",
          "| Origen | Análisis | Fecha (commit) |", "|---|---|---|"]
    for origen, filas in (("Previsto en el plan antes de medir", previstos), ("Modificado después de medir los tiempos", modificados),
                          ("Post hoc o complementario", post_hoc)):
        for nombre, reg in filas:
            t.append(f"| {origen} | {nombre} | {fecha_de(reg)} |")
    t += ["", "## Tabla R01-b. Estado de cada criterio", "",
          "| Criterio | Kit de la medición | Estado |", "|---|---|---|"]
    for criterio, kit, estado in tabla_criterios(c):
        t.append(f"| {criterio} | {kit} | {estado} |")
    t += ["", "La clasificación vale para el entorno sintético y no es una aceptación operativa.", ""]
    return "\n".join(t)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--salida", default=os.path.join(RAIZ, "docs", "medicion-2026-11-16-desviaciones.md"))
    args = ap.parse_args(argv)
    texto = informe_md(cifras())
    io.open(args.salida, "w", encoding="utf-8", newline="\n").write(texto)
    print(texto)
    return 0


if __name__ == "__main__":
    sys.exit(main())
