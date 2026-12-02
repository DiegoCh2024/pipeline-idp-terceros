# -*- coding: utf-8 -*-
"""
Reproducción integral de la evaluación desde una copia limpia (revisión de la asesora, R16, punto 2).

1. Saca una copia limpia del repositorio (git worktree, en una carpeta temporal) y una copia del código de la versión 1 del
   prototipo (etiqueta evaluacion-congelada, la de la medición de tiempos; R20), y corre todo en la copia limpia con el prototipo
   de la versión 1 (IDP_CODIGO), sin datos de este equipo:
   - regenera el kit de la medición (semilla 3102, 8 de noviembre de 2026) con el código del commit con que se armó, le pasa la
     verdad de referencia y copia los PDF por documento, y compara sus huellas con las registradas;
   - corre la extracción de la versión 1 sobre esos PDF y compara la huella de las 180 salidas con la registrada;
   - corre las evaluaciones que no necesitan datos de fuera del repositorio (clasificación, extracción, alertas, intervalos,
     paquetes, casos sembrados, causales sembradas, escenarios, proporción esperada al cierre del mes, flujo de inclusión y
     registro de desviaciones)
     sobre las rutas versionadas;
   - pregunta a git qué archivos versionados cambiaron: si ninguno, los resultados se reproducen igual.
2. Lista lo que necesita datos de fuera del repositorio con la huella SHA-256 registrada, los resultados que dependen de cada uno y
   el motivo por el que no se publica.
Escribe resultados/reproduccion_integral.{md,json}. Con --registrar-referencia, en cambio, calcula las huellas de referencia desde los
archivos de este equipo y las guarda en resultados/reproduccion/huellas_de_referencia.json.

Uso:
    python scripts/evaluacion/reproducir_todo.py [--commit HEAD] [--conservar]
    python scripts/evaluacion/reproducir_todo.py --registrar-referencia [--hoja-de-apuntes RUTA] [--libro-tamano RUTA]
"""
import argparse
import fnmatch
import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
ETIQUETA = "evaluacion-congelada"
REFERENCIA = os.path.join(RAIZ, "resultados", "reproduccion", "huellas_de_referencia.json")
KIT = {"carpeta": "sinteticos_kit_medicion_2026-11-08", "semilla": 3102, "hoy": "2026-11-08", "commit_del_generador": "d1ba2e0"}
MED = "resultados/medicion_2026-11-16"
EXTERNOS = [
    {"nombre": "Hoja de apuntes de la sesión del 16 de noviembre de 2026", "clave": "hoja_de_apuntes",
     "resultados": [f"{MED}/oe4_tiempos_sus.md", f"{MED}/sensibilidad.md", f"{MED}/inferencia_por_gestor.md",
                    f"{MED}/ric_y_wilson.md", f"{MED}/conciliacion_y_carga.md"],
     "motivo": "Duraciones por par de cuatro gestores: con tan pocos participantes, las filas por sesión permitirían reconocerlos "
               "(consentimiento de la medición)."},
    {"nombre": "Formularios de la vía manual guardados en el ambiente de calidad (40 PDF)", "clave": "formularios_calidad",
     "resultados": [f"{MED}/exactitud_digitacion.md", f"{MED}/oe4_manual.md", f"{MED}/sensibilidad_exactitud.md",
                    f"{MED}/r07_origen_vacios.md", f"{MED}/a1_persistencia.md"],
     "motivo": "Formularios impresos de la plataforma de la organización (aunque los datos son sintéticos, el formato es suyo)."},
    {"nombre": "Libro de tamaño de muestra con el extracto de la bandeja", "clave": "libro_tamano",
     "resultados": ["resultados/linea_base/tamano_seguimiento.md", "resultados/linea_base/efecto_diseno_extracto.md"],
     "motivo": "Registros de la organización, anonimizados; solo se publican agregados por canal."},
    {"nombre": "Libro A1 de persistencia del formulario (anotado por el autor)", "clave": "libro_a1",
     "resultados": [f"{MED}/a1_persistencia.md", f"{MED}/r07_origen_vacios.md"],
     "motivo": "Anotaciones del autor sobre trámites del ambiente de calidad, con sus números."},
]
# A3: la copia pública del repositorio no trae el historial completo. El commit con que se armó el kit solo está en el repositorio
# privado; en el público está su gemelo, con el mismo código (src, scripts, config, requirements y cuaderno idénticos).
GEMELOS_PUBLICOS = {"d1ba2e0": "1360a91"}
# Pasos que necesitan el historial completo: sus fechas e identificadores son los de ese historial, que está en el repositorio privado
PASOS_CON_HISTORIAL = {"Registro de desviaciones"}
RUTAS_LOCALES = {"formularios_calidad": os.path.join(RAIZ, "sinteticos_formularios_calidad"),
                 "libro_a1": os.path.join(RAIZ, "sinteticos_formularios_calidad",
                                          "A1_persistencia_del_formulario_diligenciado.xlsx")}


def huella_de_archivo(ruta):
    h = hashlib.sha256()
    with open(ruta, "rb") as f:
        for bloque in iter(lambda: f.read(1 << 20), b""):
            h.update(bloque)
    return h.hexdigest()


def huella_de_carpeta(carpeta, patron="*", excluir=()):
    """Una huella para todos los archivos de una carpeta que cumplen el patrón: SHA-256 de «nombre huella» ordenados."""
    nombres = sorted(n for n in os.listdir(carpeta) if fnmatch.fnmatch(n, patron) and n not in excluir)
    lineas = "".join(f"{n} {huella_de_archivo(os.path.join(carpeta, n))}\n" for n in nombres)
    return hashlib.sha256(lineas.encode("utf-8")).hexdigest()


def clasificar_estado(porcelana):
    distintos, nuevos = [], []
    for linea in porcelana.splitlines():
        if not linea.strip():
            continue
        estado, ruta = linea[:2], linea[3:].strip()
        (nuevos if estado == "??" else distintos).append(ruta)
    return {"distintos": sorted(distintos), "nuevos": sorted(nuevos)}


def _git(*args, cwd=RAIZ, check=True):
    return subprocess.run(["git", "-C", cwd] + list(args), capture_output=True, text=True, encoding="utf-8", check=check)


def existe_commit(commit, cwd=RAIZ):
    return _git("cat-file", "-e", f"{commit}^{{commit}}", cwd=cwd, check=False).returncode == 0


def commit_disponible(commit, cwd=RAIZ):
    """El commit pedido si está en este repositorio; si no, su gemelo público (mismo código)."""
    for candidato in (commit, GEMELOS_PUBLICOS.get(commit)):
        if candidato and existe_commit(candidato, cwd=cwd):
            return candidato
    raise RuntimeError(f"el commit {commit} no está en este repositorio ni tiene un gemelo público disponible")


def historial_completo(original, commit, cwd=RAIZ):
    """El historial es el completo si el commit original del kit es antecesor del reproducido. No basta con que el objeto exista:
    un clon hecho desde una carpeta local copia también objetos que no pertenecen al historial de la rama."""
    return _git("merge-base", "--is-ancestor", original, commit, cwd=cwd, check=False).returncode == 0


def paso_disponible(nombre, comando, limpia, historial_completo):
    """(se corre, motivo): un paso no se corre si su programa no está en la copia o si necesita el historial completo."""
    programa = comando[0]
    if not os.path.isabs(programa) and not os.path.exists(os.path.join(limpia, programa)):
        return False, f"el programa ({programa}) está en el repositorio privado, no en esta copia"
    if nombre in PASOS_CON_HISTORIAL and not historial_completo:
        return False, ("necesita el historial completo de git, que está en el repositorio privado: sus fechas e identificadores "
                       "son los de ese historial")
    return True, ""


def _sin_rutas_locales(texto, rotulos):
    """El comando tal como se corrió, con las carpetas temporales de este equipo cambiadas por un rótulo."""
    for ruta, rotulo in rotulos.items():
        texto = texto.replace(ruta, rotulo).replace(ruta.replace("\\", "/"), rotulo)
    return texto


def _correr(pasos, nombre, comando, cwd, rotulos=None, codigo=None):
    inicio = time.time()
    entorno = dict(os.environ, PYTHONIOENCODING="utf-8")
    if codigo:
        entorno["IDP_CODIGO"] = codigo     # el prototipo que importan los scripts: el de la versión 1
    r = subprocess.run([sys.executable, "-X", "utf8"] + comando, cwd=cwd, capture_output=True, text=True, encoding="utf-8",
                       env=entorno)
    salida = (r.stdout.strip().splitlines() or [""])[-1][:200] if r.returncode == 0 else r.stderr.strip()[-400:]
    pasos.append({"paso": nombre, "comando": _sin_rutas_locales("python " + " ".join(comando), rotulos or {}), "codigo": r.returncode,
                  "segundos": round(time.time() - inicio, 1), "salida": _sin_rutas_locales(salida, rotulos or {})})
    if r.returncode != 0:
        raise RuntimeError(f"falló el paso «{nombre}»: {r.stderr.strip()[-400:]}")


def _huellas_del_kit(kit):
    return {"verdad_kit.json": huella_de_archivo(os.path.join(kit, "4_verdad_y_manifiesto", "verdad_kit.json")),
            "manifiesto_sha256.csv": huella_de_archivo(os.path.join(kit, "4_verdad_y_manifiesto", "manifiesto_sha256.csv")),
            "registro_del_kit.json": huella_de_archivo(os.path.join(kit, "registro_del_kit.json")),
            "pdfs_por_doc_id": huella_de_carpeta(os.path.join(kit, "6_pdfs_por_doc_id"), "*.pdf"),
            "json_prototipo_v1": huella_de_carpeta(os.path.join(kit, "8_json_prototipo_v1"), "MED-*.json")}


# ------------------------------------------------------------------------------------------------------------ referencia
def registrar_referencia(hoja_de_apuntes=None, libro_tamano=None):
    kit = os.path.join(RAIZ, KIT["carpeta"])
    rutas = dict(RUTAS_LOCALES, hoja_de_apuntes=hoja_de_apuntes, libro_tamano=libro_tamano)
    externos = {}
    for e in EXTERNOS:
        ruta = rutas.get(e["clave"])
        if ruta and os.path.isdir(ruta):
            externos[e["clave"]] = {"huella": huella_de_carpeta(ruta, "*.pdf"), "tipo": "carpeta (PDF)"}
        elif ruta and os.path.isfile(ruta):
            externos[e["clave"]] = {"huella": huella_de_archivo(ruta), "tipo": "archivo"}
        else:
            externos[e["clave"]] = {"huella": None, "tipo": "no disponible al registrar"}
    ref = {"kit": dict(KIT, huellas=_huellas_del_kit(kit)), "externos": externos}
    os.makedirs(os.path.dirname(REFERENCIA), exist_ok=True)
    io.open(REFERENCIA, "w", encoding="utf-8", newline="\n").write(json.dumps(ref, ensure_ascii=False, indent=2))
    return ref


# ------------------------------------------------------------------------------------------------------------ reproducción
def reproducir(commit="HEAD", conservar=False):
    with io.open(REFERENCIA, encoding="utf-8") as f:
        ref = json.load(f)
    tmp = tempfile.mkdtemp(prefix="reproducir_")
    limpia, codigo_kit = os.path.join(tmp, "limpia"), os.path.join(tmp, "codigo_kit")
    codigo_v1 = os.path.join(tmp, "codigo_v1")
    pasos, kit_ok = [], {}
    try:
        original = ref["kit"]["commit_del_generador"]
        completo = historial_completo(original, commit)
        generador = original if completo else commit_disponible(GEMELOS_PUBLICOS.get(original, original))
        _git("worktree", "add", "--detach", limpia, commit)
        _git("worktree", "add", "--detach", codigo_kit, generador)
        _git("worktree", "add", "--detach", codigo_v1, f"{ETIQUETA}^{{commit}}")
        commit_completo = _git("rev-parse", commit).stdout.strip()
        kit = os.path.join(limpia, KIT["carpeta"])
        hoja, pdfs, salidas_json = (os.path.join(kit, "3_hoja_de_captura.xlsx"), os.path.join(kit, "6_pdfs_por_doc_id"),
                                    os.path.join(kit, "8_json_prototipo_v1"))
        rotulos = {limpia: "<copia limpia>", codigo_kit: "<código del kit>", codigo_v1: "<código de la versión 1>"}

        def correr(nombre, comando, cwd):
            _correr(pasos, nombre, comando, cwd, rotulos, codigo_v1)
        correr("Kit de la medición con el código con que se armó",
               ["scripts/evaluacion/armar_kit_medicion.py", kit, "--semilla", str(KIT["semilla"]), "--hoy", KIT["hoy"]], codigo_kit)
        correr("Verdad de referencia y PDF por documento", ["scripts/evaluacion/verdad_desde_kit.py", kit, "--pdfs", pdfs], limpia)
        correr("Casilla 53 en la verdad", ["scripts/evaluacion/verdad_desde_kit.py", kit, "--casilla-53"], limpia)
        # el programa de extracción tal como quedó en la versión 1, con su propio prototipo
        correr("Extracción con la versión 1", [os.path.join(codigo_v1, "scripts", "evaluar_oe4.py"), "extraer", hoja, pdfs,
                                              salidas_json], codigo_v1)
        obtenidas = _huellas_del_kit(kit)
        kit_ok = {k: obtenidas[k] == v for k, v in ref["kit"]["huellas"].items()}
        evaluaciones = [
            ("Clasificación", ["scripts/evaluacion/evaluar_clasificacion.py", hoja, pdfs, "--salida", f"{MED}/oe4_clasificacion.md"]),
            ("Extracción (métricas)", ["scripts/evaluacion/evaluar_extraccion.py", hoja, salidas_json, "--salida",
                                      f"{MED}/oe4_extraccion.md"]),
            ("Alerta de confianza", ["scripts/evaluacion/evaluar_alertas.py", hoja, salidas_json, "--salida", f"{MED}/oe4_alertas.md"]),
            ("Intervalos de Wilson del kit", ["scripts/evaluacion/intervalos_kit.py"]),
            ("Auditoría independiente de la verdad", ["scripts/evaluacion/auditoria_verdad.py"]),
            ("Paquetes frente al esquema", ["scripts/evaluacion/validar_paquetes_kit.py"]),
            ("Casos sembrados y puntaje (Apéndice H)", ["scripts/evaluacion/reproducir_con_v1.py"]),
            ("Causales sembradas (Tabla 14)", ["scripts/evaluacion/causales_sembradas.py", "--hoy", "2026-11-16", "--salida",
                                              "resultados/causales_sembradas_v1.md"]),
            ("Caso del dígito de verificación", ["scripts/evaluacion/verificar_caso_dv.py"]),
            ("Escenarios de alerta y aprobación", ["scripts/evaluacion/escenarios_alerta_aprobacion.py"]),
            ("Cota de lo guardado en la plataforma", ["scripts/evaluacion/cota_concordancia_plataforma.py"]),
            ("Proporción esperada al cierre del mes", ["scripts/evaluacion/analizar_concentracion.py", "--esperado", "2026-04", "2026-09"]),
            ("Figura del flujo de inclusión", ["informe/herramientas/figuras_108.py"]),
            ("Registro de desviaciones", ["scripts/evaluacion/registro_desviaciones.py"]),
            ("Diccionario de campos", ["scripts/evaluacion/diccionario_campos.py"]),
            ("Ejemplos de entrada y salida", ["scripts/evaluacion/ejemplos_sinteticos.py"]),
        ]
        for nombre, comando in evaluaciones:
            corre, motivo = paso_disponible(nombre, comando, limpia, completo)
            if corre:
                correr(nombre, comando, limpia)
            else:
                pasos.append({"paso": nombre, "comando": "python " + " ".join(comando), "codigo": None, "segundos": 0,
                              "salida": "", "motivo": motivo})
        # git diff compara el contenido (normaliza el fin de línea de la copia limpia); git status marcaría como cambiado un
        # archivo reescrito con LF aunque el contenido sea el mismo
        rutas = ("resultados", "docs", "informe")
        cambiados = _git("diff", "--name-only", "--", *rutas, cwd=limpia).stdout.split()
        nuevos = _git("ls-files", "--others", "--exclude-standard", "--", *rutas, cwd=limpia).stdout.split()
        estado = clasificar_estado("".join(f" M {x}\n" for x in cambiados) + "".join(f"?? {x}\n" for x in nuevos))
        return {"commit": commit_completo, "etiqueta": ETIQUETA, "commit_del_generador": generador, "pasos": pasos, "kit": kit_ok,
                **estado,
                "externos": [dict(e, huella=ref["externos"].get(e["clave"], {}).get("huella")) for e in EXTERNOS]}
    finally:
        if not conservar:
            for carpeta in (limpia, codigo_kit, codigo_v1):
                _git("worktree", "remove", "--force", carpeta, check=False)
            shutil.rmtree(tmp, ignore_errors=True)


def informe_md(r):
    t = ["# Reproducción integral desde una copia limpia", "",
         f"Commit reproducido: `{r['commit'][:10]}`; código del prototipo igual a la etiqueta `{r['etiqueta']}`. Generado por "
         "scripts/evaluacion/reproducir_todo.py en una copia limpia del repositorio, sin datos de este equipo.", "",
         f"Kit armado con el código del commit `{r.get('commit_del_generador', '')}`"
         + (f" (gemelo público de `{next(k for k, v in GEMELOS_PUBLICOS.items() if v == r['commit_del_generador'])}`, "
            "con el mismo código)" if r.get("commit_del_generador") in GEMELOS_PUBLICOS.values() else "") + ".", "",
         "## Pasos", "", "| Paso | Comando | Segundos |", "|---|---|---|"]
    for p in r["pasos"]:
        if p.get("codigo") is None and p.get("motivo"):
            t.append(f"| {p['paso']} | `{p['comando']}` | no se corrió: {p['motivo']} |")
        else:
            t.append(f"| {p['paso']} | `{p['comando']}` | {str(p['segundos']).replace('.', ',')} |")
    kit_igual = all(r["kit"].values()) if r["kit"] else False
    t += ["", "## Resultado", "",
          f"- Kit regenerado y salidas de la versión 1 iguales a las registradas: {'sí' if kit_igual else 'no'} ("
          + ", ".join(f"{k}: {'igual' if v else 'distinto'}" for k, v in r["kit"].items()) + ").",
          f"- Archivos versionados que cambiaron al reproducir: {len(r['distintos'])}"
          + (": " + ", ".join(r["distintos"]) if r["distintos"] else " (todos los resultados se reproducen igual)") + ".",
          f"- Archivos nuevos que no están versionados: {len(r['nuevos'])}" + (": " + ", ".join(r["nuevos"]) if r["nuevos"] else "")
          + ".", "",
          "## Lo que necesita datos de fuera del repositorio", "",
          "| Entrada | Huella SHA-256 registrada | Resultados que dependen de ella | Por qué no se publica |", "|---|---|---|---|"]
    for e in r["externos"]:
        # en grupos de 8 caracteres, como en el LEEME de la medición: un tramo largo de dígitos parecería un número de cuenta
        t.append(f"| {e['nombre']} | {('`' + e['huella'][:8] + ' ' + e['huella'][8:16] + '…`') if e['huella'] else 'no registrada'} | "
                 f"{', '.join(os.path.basename(x) for x in e['resultados'])} | {e['motivo']} |")
    t += ["", "Con esas entradas, los comandos de cada resultado están en docs/reproducir-la-evaluacion.md.", ""]
    return "\n".join(t)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--commit", default="HEAD")
    ap.add_argument("--conservar", action="store_true", help="no borra la copia limpia al terminar")
    ap.add_argument("--registrar-referencia", action="store_true")
    ap.add_argument("--hoja-de-apuntes", default=None)
    ap.add_argument("--libro-tamano", default=None)
    ap.add_argument("--salida", default=os.path.join(RAIZ, "resultados", "reproduccion_integral"))
    args = ap.parse_args(argv)
    if args.registrar_referencia:
        ref = registrar_referencia(args.hoja_de_apuntes, args.libro_tamano)
        print(json.dumps(ref, ensure_ascii=False, indent=2))
        return 0
    r = reproducir(args.commit, args.conservar)
    io.open(args.salida + ".json", "w", encoding="utf-8", newline="\n").write(json.dumps(r, ensure_ascii=False, indent=2))
    io.open(args.salida + ".md", "w", encoding="utf-8", newline="\n").write(informe_md(r))
    print(informe_md(r))
    return 0 if (all(r["kit"].values()) and not r["distintos"]) else 1


if __name__ == "__main__":
    sys.exit(main())
