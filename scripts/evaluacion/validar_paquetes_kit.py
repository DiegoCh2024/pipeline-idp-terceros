# -*- coding: utf-8 -*-
"""
Paquetes de salida del kit frente al esquema publicado, con sintéticos (revisión de la asesora, R13; comentario 110).

Construye con la versión 1 del prototipo (paquetes.construir_paquetes, sin cambiar reglas) los dos paquetes de cada tercero del
kit, a partir de lo que el prototipo ya extrajo de sus documentos (carpeta 8_json_prototipo_v1 del kit), y verifica:
  - validez frente a los esquemas publicados en docs/esquemas/ (y que esos esquemas son los mismos que usa el código);
  - trazabilidad: el código del trámite, la versión del paquete, la hora de generación y una huella SHA-256 que se recalcula aquí,
    sin la función del prototipo;
  - personas: las de la verdad del generador (representantes y socios) que llegan al paquete para listas con su número;
  - origen de los campos del paquete para el ERP: campos con un origen registrado (extraído, manual o interpretado) frente a
    todos los campos, y los «ausente» por campo y tipo de persona;
  - omisiones silenciosas: un campo que la verdad trae y el paquete no, sin que el paquete lo declare (campos ausentes de la
    cobertura o una alerta que lo nombre), y una persona de la verdad que falta sin una alerta de personas.
El medio de pago no está en la verdad del kit: se toma transferencia si el tercero tiene certificación bancaria y tarjeta de crédito
si no la tiene. Solo publica agregados: ningún NIT, nombre ni número.

Uso:
    python scripts/evaluacion/validar_paquetes_kit.py [--kit sinteticos_kit_medicion_2026-11-08]
        [--salida resultados/validacion_paquetes]   (escribe .md y .json)
"""
import argparse
import hashlib
import io
import json
import os
import subprocess
import sys
from collections import Counter

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.join(os.environ.get("IDP_CODIGO") or RAIZ, "src"))
import idp_terceros  # noqa: E402,F401  el prototipo queda fijado en la copia evaluada (IDP_CODIGO) aunque otro script agregue después su src/
ESQUEMAS = {"listas_restrictivas": "paquete_listas_restrictivas.schema.json", "erp": "paquete_erp.schema.json"}
ETIQUETA = "evaluacion-congelada"
KIT_3102 = os.path.join(RAIZ, "sinteticos_kit_medicion_2026-11-08")

# Campo de la verdad -> campo del tercero en el paquete para el ERP, y alertas que declaran su ausencia
CAMPOS_TERCERO = {"nit": ("nit", {"TERCERO_SIN_NIT"}), "nombre": ("razon_social_o_nombre", {"TERCERO_SIN_NOMBRE"}),
                  "direccion": ("direccion", set()), "ciudad": ("ciudad", set()),
                  "correo": ("correo_electronico", set()), "telefono": ("telefono", set()),
                  "ciiu": ("actividad_economica_principal_ciiu", set())}
CAMPOS_CUENTA = {"banco": ("banco", set()), "tipo_cuenta": ("tipo_cuenta", set()),
                 "numero_cuenta": ("numero_cuenta", {"TRANSFERENCIA_SIN_CUENTA"}), "titular": ("nombre_titular", set())}
# Alertas del paquete para listas que avisan que pueden faltar personas
ALERTAS_DE_PERSONAS = {"SIN_REPRESENTANTES", "RUT_SIN_HOJA_REPRESENTANTES", "RUT_SIN_HOJA_SOCIOS", "TABLA_REPRESENTANTES_NO_LEIDA",
                       "PARTICIPACION_INCOMPLETA", "PERSONA_EN_UNA_SOLA_FUENTE"}


def _codigos(paquete):
    return {a["codigo"] for a in paquete.get("alertas") or []}


def _numeros_de_la_verdad(verdad):
    return {p["numero"] for p in (verdad.get("representantes") or []) + (verdad.get("socios") or []) if p.get("numero")}


def personas_frente_a_la_verdad(paquete_listas, verdad):
    """(personas de la verdad que están en el paquete con su número, personas de la verdad)."""
    esperadas = _numeros_de_la_verdad(verdad)
    halladas = {p.get("numero_identificacion") for p in paquete_listas.get("personas_relacionadas") or []}
    return len(esperadas & halladas), len(esperadas)


def campos_con_origen(paquete_erp):
    """(campos con origen registrado, campos con entrada de origen). «ausente» no es un origen."""
    origen = paquete_erp.get("origen_de_campos") or {}
    registrados = sum(1 for o in origen.values() if (o or {}).get("origen") not in (None, "", "ausente"))
    return registrados, len(origen)


def omisiones_silenciosas(paquetes, verdad, con_banco):
    """Campos (y «persona») que la verdad trae, el paquete no y el paquete no declara."""
    erp, listas = paquetes["erp"], paquetes["listas"]
    ausentes_declarados = set((erp.get("cobertura") or {}).get("campos_ausentes") or [])
    codigos_erp = _codigos(erp)
    salida = []
    grupos = [(CAMPOS_TERCERO, erp.get("tercero") or {})]
    if con_banco:
        grupos.append((CAMPOS_CUENTA, ((erp.get("pago") or {}).get("certificacion_bancaria") or {})))
    for campos, destino in grupos:
        for campo_verdad, (campo_paquete, alertas) in campos.items():
            if verdad.get(campo_verdad) in (None, "") or destino.get(campo_paquete) not in (None, ""):
                continue
            if campo_paquete in ausentes_declarados or codigos_erp & alertas:
                continue
            salida.append(campo_paquete)
    encontradas, esperadas = personas_frente_a_la_verdad(listas, verdad)
    if encontradas < esperadas and not (_codigos(listas) & ALERTAS_DE_PERSONAS):
        salida.append("persona")
    return salida


def _mismas_palabras(a, b):
    return bool(a and b) and sorted(a.upper().split()) == sorted(b.upper().split()) and a.upper() != b.upper()


def cargar_esquemas():
    salida = {}
    for tipo, archivo in ESQUEMAS.items():
        with io.open(os.path.join(RAIZ, "docs", "esquemas", archivo), encoding="utf-8") as f:
            salida[tipo] = json.load(f)
    return salida


def errores_de_esquema(paquete, esquemas):
    import jsonschema
    esquema = esquemas.get(paquete.get("tipo_paquete"))
    if esquema is None:
        return ["tipo_paquete desconocido"]
    return sorted(e.message for e in jsonschema.Draft202012Validator(esquema).iter_errors(paquete))


def huella(paquete):
    """SHA-256 del contenido sin la hora de generación ni la propia huella (la regla que declara el esquema)."""
    base = {k: v for k, v in paquete.items() if k not in ("generado_en", "huella_sha256")}
    return hashlib.sha256(json.dumps(base, sort_keys=True, ensure_ascii=False, default=str).encode("utf-8")).hexdigest()


def trazable(paquete, codigo):
    return (paquete.get("codigo_tramite") == codigo and isinstance(paquete.get("version_paquete"), int)
            and bool(paquete.get("generado_en")) and paquete.get("huella_sha256") == huella(paquete))


def _congelado():
    """El código que se importa (IDP_CODIGO o el repositorio) es el de la etiqueta de la versión 1."""
    codigo = os.environ.get("IDP_CODIGO") or RAIZ
    r = subprocess.run(["git", "-C", codigo, "diff", "--quiet", ETIQUETA, "--", "src", "config", "Pipeline_IDP_Terceros.ipynb"])
    return r.returncode == 0


def tramites_del_kit(kit):
    sys.path.insert(0, os.path.join(os.environ.get("IDP_CODIGO") or RAIZ, "src"))
    import idp_terceros  # noqa: E402,F401  el prototipo queda fijado en la copia evaluada (IDP_CODIGO) aunque otro script agregue después su src/
    from idp_terceros.modulo1 import FLUJO_GESTION_INTERNA
    with io.open(os.path.join(kit, "4_verdad_y_manifiesto", "verdad_kit.json"), encoding="utf-8") as f:
        verdad = json.load(f)
    carpeta = os.path.join(kit, "8_json_prototipo_v1")

    def leer(codigo, tipo):
        ruta = os.path.join(carpeta, f"{codigo}_{tipo}.json")
        if not os.path.exists(ruta):
            return None
        with io.open(ruta, encoding="utf-8") as f:
            return json.load(f)

    for codigo, v in verdad.items():
        cb = leer(codigo, "BANCO")
        yield codigo, v, {"codigo": codigo, "flujo": FLUJO_GESTION_INTERNA, "tipo_persona_esperado": v["tipo_persona"],
                          "rut_resultado": leer(codigo, "RUT"), "cc_resultado": leer(codigo, "CAMARA"),
                          "cert_bancaria_resultado": cb, "medio_pago": "transferencia" if cb else "tarjeta_credito"}


def evaluar(kit):
    sys.path.insert(0, os.path.join(os.environ.get("IDP_CODIGO") or RAIZ, "src"))
    import idp_terceros  # noqa: E402,F401  el prototipo queda fijado en la copia evaluada (IDP_CODIGO) aunque otro script agregue después su src/
    from idp_terceros import paquetes as pq
    esquemas = cargar_esquemas()
    r = {"kit": os.path.basename(os.path.normpath(kit)), "codigo_congelado": _congelado(),
         "esquemas_publicados_iguales_al_codigo": all(esquemas[t] == pq.ESQUEMAS_PAQUETES[t] for t in esquemas),
         "terceros": 0, "por_tipo": Counter(), "con_certificacion": 0,
         "validos": Counter(), "validos_segun_el_prototipo": Counter(), "trazables": Counter(),
         "estados": {"listas": Counter(), "erp": Counter()}, "alertas": {"listas": Counter(), "erp": Counter()},
         "juridicas_con_todas_sus_personas": 0, "juridicas": 0, "personas_halladas": 0, "personas_esperadas": 0,
         "campos_con_origen": 0, "campos_con_entrada_de_origen": 0, "origen_ausente": Counter(),
         "alertas_por_tipo": {"listas": Counter(), "erp": Counter()}, "titular_mismas_palabras_en_otro_orden": 0,
         "omisiones_silenciosas": Counter(),
         "terceros_con_omision_silenciosa": 0}
    for codigo, verdad, tramite in tramites_del_kit(kit):
        paquetes = pq.construir_paquetes(tramite)
        r["terceros"] += 1
        r["por_tipo"][verdad["tipo_persona"]] += 1
        r["con_certificacion"] += tramite["cert_bancaria_resultado"] is not None
        for nombre, p in paquetes.items():
            r["validos"][nombre] += not errores_de_esquema(p, esquemas)
            r["validos_segun_el_prototipo"][nombre] += not pq.validar_paquete(p)
            r["trazables"][nombre] += trazable(p, codigo)
            r["estados"][nombre][p["estado"]] += 1
            # en orden: un set de cadenas cambia de orden con la semilla de hash de cada proceso, y el JSON no se reproduciría
            r["alertas"][nombre].update(sorted(_codigos(p)))
            r["alertas_por_tipo"][nombre].update(f"{verdad['tipo_persona']} {c}" for c in sorted(_codigos(p)))
        if "TITULAR_CUENTA_NOMBRE_DISTINTO" in _codigos(paquetes["erp"]):
            r["titular_mismas_palabras_en_otro_orden"] += _mismas_palabras(verdad.get("titular"), verdad.get("nombre"))
        if verdad["tipo_persona"] == "juridica":
            h, e = personas_frente_a_la_verdad(paquetes["listas"], verdad)
            r["juridicas"] += 1
            r["personas_halladas"] += h
            r["personas_esperadas"] += e
            r["juridicas_con_todas_sus_personas"] += h == e
        c, t = campos_con_origen(paquetes["erp"])
        r["campos_con_origen"] += c
        r["campos_con_entrada_de_origen"] += t
        r["origen_ausente"].update(f"{verdad['tipo_persona']} {k}" for k, o in paquetes["erp"]["origen_de_campos"].items()
                                   if (o or {}).get("origen") in (None, "", "ausente"))
        om = omisiones_silenciosas(paquetes, verdad, con_banco=tramite["cert_bancaria_resultado"] is not None)
        r["omisiones_silenciosas"].update(om)
        r["terceros_con_omision_silenciosa"] += bool(om)
    return json.loads(json.dumps(r))


def informe_md(r):
    si = lambda b: "sí" if b else "no"  # noqa: E731
    n = r["terceros"]
    t = ["# Paquetes de salida del kit frente al esquema, con sintéticos", "",
         f"Kit {r['kit']}: {n} terceros ({r['por_tipo'].get('juridica', 0)} jurídicas y {r['por_tipo'].get('natural', 0)} "
         f"naturales; {r['con_certificacion']} con certificación bancaria). Paquetes construidos con la versión 1 (código igual a "
         f"la etiqueta {ETIQUETA}: {si(r['codigo_congelado'])}) a partir de lo que el prototipo extrajo de los documentos. "
         "Medio de pago: transferencia si hay certificación bancaria, tarjeta de crédito si no. Son documentos sintéticos del "
         "generador: la verificación muestra que las comprobaciones funcionan, no con qué frecuencia fallan en la operación.", "",
         f"Los esquemas publicados en docs/esquemas/ son los mismos que usa el código: {si(r['esquemas_publicados_iguales_al_codigo'])}.",
         "", "## Esquema y trazabilidad", "",
         "| Paquete | Válidos frente al esquema publicado | Válidos según el prototipo | Trazables | Listo | Listo con alertas | No listo |",
         "|---|---|---|---|---|---|---|"]
    for nombre, etiqueta in (("listas", "Para listas restrictivas"), ("erp", "Para el ERP")):
        e = r["estados"][nombre]
        t.append(f"| {etiqueta} | {r['validos'].get(nombre, 0)} de {n} | {r['validos_segun_el_prototipo'].get(nombre, 0)} de {n} | "
                 f"{r['trazables'].get(nombre, 0)} de {n} | {e.get('LISTO', 0)} | {e.get('LISTO_CON_ALERTAS', 0)} | "
                 f"{e.get('NO_LISTO', 0)} |")
    t += ["", "Trazable: el paquete trae el código del trámite, la versión y la hora de generación, y su huella SHA-256 se recalcula "
          "igual fuera del prototipo.", "", "Alertas (paquetes que traen cada código):", ""]
    for nombre, etiqueta in (("listas", "para listas"), ("erp", "para el ERP")):
        codigos = ", ".join(f"{c} {k}" for c, k in sorted(r["alertas_por_tipo"][nombre].items())) or "ninguna"
        t.append(f"- Paquete {etiqueta}, por tipo de persona: {codigos}.")
    t += ["", f"De los paquetes con TITULAR_CUENTA_NOMBRE_DISTINTO, {r['titular_mismas_palabras_en_otro_orden']} son el mismo "
          "nombre con las palabras en otro orden en la certificación bancaria: la alerta pide una revisión que no corresponde a un "
          "error. Es una alerta y no un bloqueo, y esos paquetes ya salían con alertas por la confianza del número de cuenta."]
    po = r["campos_con_origen"] / r["campos_con_entrada_de_origen"] if r["campos_con_entrada_de_origen"] else 0
    pct = f"{100 * po:.1f}".replace(".", ",")
    om = ", ".join(f"{c} {k}" for c, k in sorted(r["omisiones_silenciosas"].items())) or "ninguna"
    aus = ", ".join(f"{c} {k}" for c, k in sorted(r["origen_ausente"].items())) or "ninguno"
    t += ["", "## Personas, origen y omisiones", "",
          f"- Jurídicas con todas sus personas (representantes y socios de la verdad, con su número): "
          f"{r['juridicas_con_todas_sus_personas']} de {r['juridicas']}; personas: {r['personas_halladas']} de "
          f"{r['personas_esperadas']}.",
          f"- Campos del paquete para el ERP con su origen registrado (extraído, manual o interpretado): {r['campos_con_origen']} "
          f"de {r['campos_con_entrada_de_origen']} ({pct} %). Figuran como «ausente»: {aus}. El tamaño de la empresa sale del "
          "certificado de cámara, que no se exige a las personas naturales.",
          f"- Omisiones silenciosas (un campo o una persona de la verdad que el paquete no trae ni declara): {om}; terceros con "
          f"alguna: {r['terceros_con_omision_silenciosa']} de {n}.", ""]
    return "\n".join(t)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--kit", default=KIT_3102)
    ap.add_argument("--salida", default=os.path.join(RAIZ, "resultados", "validacion_paquetes"))
    args = ap.parse_args(argv)
    r = evaluar(args.kit)
    io.open(args.salida + ".json", "w", encoding="utf-8", newline="\n").write(json.dumps(r, ensure_ascii=False, indent=2))
    io.open(args.salida + ".md", "w", encoding="utf-8", newline="\n").write(informe_md(r))
    print(informe_md(r))
    return 0 if r["codigo_congelado"] else 2


if __name__ == "__main__":
    sys.exit(main())
