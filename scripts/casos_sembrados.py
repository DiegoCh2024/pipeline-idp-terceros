# -*- coding: utf-8 -*-
"""
Casos sembrados para evaluar los paquetes de salida (listas restrictivas y ERP).

Genera, con una semilla, casos SINTÉTICOS con la verdad conocida: casos limpios (que no deben generar alertas) y
casos con UN defecto sembrado (con la alerta que debería dispararse). Después construye los paquetes y mide:

  - detección por tipo de defecto;
  - omisiones silenciosas: un defecto detectable que el paquete deja pasar, o cualquier defecto que sale como LISTO;
  - falsas alarmas sobre los casos limpios;
  - recall de personas (las personas reales que llegan al paquete con su número de identificación).

Hay defectos que por diseño no se pueden detectar (por ejemplo, una persona omitida en las dos fuentes, o una cédula
con un dígito cambiado que aparece en una sola fuente): se siembran igual y se reportan aparte, para que la
medición no dé una falsa tranquilidad.

Nada de lo que se genera es real: los nombres salen de listas genéricas, los números son aleatorios y los NIT tienen un
dígito de verificación válido solo para que el caso sea consistente.

Uso:
    python scripts/casos_sembrados.py --semilla 7 --limpios 200 --por-defecto 25 --salida resultados_sembrados
"""
import argparse
import copy
import csv
import json
import os
import random
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "src"))

from idp_terceros.modulo1 import FLUJO_VINCULACION  # noqa: E402
from idp_terceros.paquetes import (  # noqa: E402
    ESTADO_LISTO, ESTADO_LISTO_CON_ALERTAS, ESTADO_NO_LISTO, construir_paquete_erp, construir_paquete_listas,
)
from idp_terceros.rut import calcular_dv_nit  # noqa: E402

NOMBRES = ["ALBERTO", "BEATRIZ", "CARLOS", "DANIELA", "ESTEBAN", "FABIOLA", "GUILLERMO", "HELENA", "IVAN", "JIMENA",
           "KEVIN", "LUCIA", "MARCOS", "NATALIA", "OSCAR", "PAOLA", "RAUL", "SOFIA", "TOMAS", "VALERIA", "WILSON",
           "XIMENA", "YAIR", "ZULMA", "ANDRES", "BRENDA", "CAMILO", "DIANA", "EMILIO", "FLOR", "GABRIEL", "HUGO",
           "INES", "JAVIER", "KARLA", "LEONARDO", "MONICA", "NELSON", "OLGA", "PABLO"]
APELLIDOS = ["ACOSTA", "BERMUDEZ", "CARRILLO", "DUARTE", "ESCOBAR", "FIGUEROA", "GALVIS", "HERRERA", "IBARRA",
             "JARAMILLO", "LOZANO", "MONTOYA", "NAVARRO", "OSORIO", "PARRA", "QUINTERO", "RAMIREZ", "SALAZAR",
             "TORRES", "URIBE", "VARGAS", "YEPES", "ZAPATA", "AGUDELO", "BOTERO", "CORTES", "DELGADO", "ECHEVERRI",
             "FORERO", "GAVIRIA", "HOYOS", "IBAÑEZ", "JIMENEZ", "LONDOÑO", "MEJIA", "NIETO", "OCHOA", "PINEDA",
             "RESTREPO", "SUAREZ"]
RESPONSABILIDADES_JURIDICA_VALIDAS = [("05", "07", "42", "48"), ("05", "07", "42", "48", "52"), ("47", "07", "42", "48"),
                                      ("04", "07", "42")]
ORDEN_ESTADO = {ESTADO_LISTO: 0, ESTADO_LISTO_CON_ALERTAS: 1, ESTADO_NO_LISTO: 2}


# ---------------------------------------------------------------------
# Caso limpio
# ---------------------------------------------------------------------
def _nombre(rng):
    return f"{rng.choice(NOMBRES)} {rng.choice(NOMBRES)} {rng.choice(APELLIDOS)} {rng.choice(APELLIDOS)}"


def _nit(rng):
    base = str(rng.randint(800_000_000, 999_999_999))
    return base, str(calcular_dv_nit(base))


def _cedula(rng):
    return str(rng.randint(10_000_000, 1_999_999_999))


def _partes_100(rng, n):
    cortes = sorted(rng.sample(range(1, 10_000), n - 1)) if n > 1 else []
    puntos = [0] + cortes + [10_000]
    return [round((puntos[i + 1] - puntos[i]) / 100, 2) for i in range(n)]


def especificacion_limpia(rng, tipo=None, n_reps=None):
    """Especificación de un caso sin defectos. Todo lo que hay en el documento está bien."""
    tipo = tipo or rng.choice(["juridica"] * 4 + ["natural"])
    nit, dv = _nit(rng)
    spec = {
        "tipo": tipo, "nit": nit, "dv": dv, "ciudad": rng.choice(["Bogotá, D.C.", "Medellín", "Cali"]),
        "razon_social": f"EMPRESA SINTETICA {rng.choice(APELLIDOS)} S.A.S." if tipo == "juridica" else _nombre(rng),
        "ciiu": rng.choice(["6411", "4210", "6110", "5229", "0111", "1020"]),
        "correo": "contacto@ejemplo.test", "conf": round(rng.uniform(0.9, 0.97), 2),
        "rut_hojas": 1, "reps": [], "socios": [], "cc_tabla_ilegible": False,
        "responsabilidades": ("05", "49") if tipo == "natural" else rng.choice(RESPONSABILIDADES_JURIDICA_VALIDAS),
        "medio_pago": rng.choice(["transferencia", "tarjeta_credito"]),
        "cuenta": "".join(rng.choice("0123456789") for _ in range(11)), "titular": None, "conf_cuenta": 0.95,
        "id_titular": None,
    }
    spec["titular"] = spec["razon_social"]
    spec["id_titular"] = nit
    if tipo == "juridica":
        for i in range(n_reps or rng.randint(1, 4)):
            spec["reps"].append({"numero": _cedula(rng), "nombre": _nombre(rng), "cargo": "Representante Legal" if i == 0 else "Suplente Del Gerente",
                                 "tipo_doc": "13", "en_rut": True, "en_cc": True, "conf_rut": 0.85, "conf_cc": 0.85})
        n_socios = rng.randint(0, 4)
        porcentajes = _partes_100(rng, n_socios) if n_socios else []
        for p in porcentajes:
            if rng.random() < 0.3:
                base, d = _nit(rng)
                spec["socios"].append({"codigo": "31", "numero": base, "dv": d, "nombre": f"EMPRESA SINTETICA {rng.choice(APELLIDOS)} S.A.S.", "porcentaje": p})
            else:
                spec["socios"].append({"codigo": "13", "numero": _cedula(rng), "dv": None, "nombre": _nombre(rng), "porcentaje": p})
        spec["rut_hojas"] = 4 if spec["socios"] else 3
    return spec


def materializar(spec, indice):
    """Convierte la especificación en el trámite que recibirían los paquetes (lo que extraerían los documentos)."""
    def c(valor, conf=None):
        return {"valor": valor, "categoria": "A", "confianza": conf if conf is not None else spec["conf"]}

    nombre_clave = "razon_social" if spec["tipo"] == "juridica" else "nombre_completo"
    campos = {"nit": c(spec["nit"]), "dv": c(spec["dv"]), nombre_clave: c(spec["razon_social"]),
              "direccion_principal": c("CALLE FALSA 123"), "ciudad": c(spec["ciudad"]),
              "telefono_1": c("3000000000"), "actividad_principal_codigo": c(spec["ciiu"])}
    if spec["correo"]:
        campos["correo_electronico"] = c(spec["correo"])
    if spec["nit"] is None:
        campos["nit"] = c(None)
    rut = {"estado": "OK", "tipo_persona": spec["tipo"], "num_hojas": spec["rut_hojas"], "campos": campos,
           "responsabilidades": [{"codigo": r} for r in spec["responsabilidades"]], "banderas_tributarias": {}}
    cc = None
    if spec["tipo"] == "juridica":
        if spec["rut_hojas"] >= 3:
            rut["representantes"] = [
                {"tipo_documento_codigo": r["tipo_doc"], "numero_identificacion": r["numero"], "nombre_completo": r["nombre"],
                 "tipo_representacion_texto": "Representante legal principal", "confianza": r["conf_rut"], "hoja": 3}
                for r in spec["reps"] if r["en_rut"]]
        if spec["rut_hojas"] >= 4 or spec["socios"]:
            rut["socios"] = [
                {"tipo_documento_codigo": s["codigo"], "identificacion_raw": (s["numero"] + (s["dv"] or "")),
                 "razon_social_o_nombre": s["nombre"], "porcentaje_participacion": f"{s['porcentaje']:.2f}",
                 "nacionalidad": "COLOMBIA", "confianza": 0.8, "hoja": 4}
                for s in spec["socios"]]
        reps_cc = [{"cargo": r["cargo"], "nombre": r["nombre"].title(), "tipo_documento": "CC" if r["tipo_doc"] == "13" else "NIT",
                    "numero_identificacion": r["numero"], "confianza": r["conf_cc"]} for r in spec["reps"] if r["en_cc"]]
        if spec["cc_tabla_ilegible"]:
            reps_cc = [{"_advertencia": "No se pudo parsear la tabla", "bloque_crudo": "...", "confianza": 0.0}]
        cc = {"estado": "OK", "campos": {"nit": c(spec["nit"]), "razon_social": c(spec["razon_social"])}, "representantes": reps_cc}
    cb = None
    if spec["medio_pago"] == "transferencia" and spec["cuenta"] is not None:
        cb = {"estado": "OK", "campos": {"banco": c("BANCO SINTETICO"), "tipo_cuenta": c("AHORROS"),
                                         "numero_cuenta": c(spec["cuenta"], spec["conf_cuenta"]),
                                         "nombre_titular": c(spec["titular"]),
                                         "numero_identificacion_titular": c(spec["id_titular"])}}
    return {"codigo": f"SEM-{indice:05d}", "flujo": FLUJO_VINCULACION, "tipo_persona_esperado": spec["tipo"],
            "rut_resultado": rut, "cc_resultado": cc, "cert_bancaria_resultado": cb,
            "medio_pago": spec["medio_pago"] if spec["medio_pago"] else None}


# ---------------------------------------------------------------------
# Catálogo de defectos sembrados
# ---------------------------------------------------------------------
def _cambiar_un_digito(texto, rng):
    i = rng.randrange(len(texto))
    nuevo = rng.choice([d for d in "0123456789" if d != texto[i]])
    return texto[:i] + nuevo + texto[i + 1:]


def _transponer(texto, rng):
    pares = [i for i in range(len(texto) - 1) if texto[i] != texto[i + 1]]
    i = rng.choice(pares)
    return texto[:i] + texto[i + 1] + texto[i] + texto[i + 2:]


def _con_representantes(spec, minimo=1):
    return spec["tipo"] == "juridica" and len(spec["reps"]) >= minimo


def _con_socios(spec):
    return spec["tipo"] == "juridica" and len(spec["socios"]) >= 1


def _con_transferencia(spec):
    return spec["medio_pago"] == "transferencia"


def _ap(fn):
    return fn


DEFECTOS = []


def defecto(identificador, clase, descripcion, paquete, esperado, estado_minimo, aplicable=lambda s: True, detectable=True,
            parcial=False, base=None):
    """Registra un defecto. `esperado`: códigos de alerta (basta uno). `detectable=False`: no se puede detectar por diseño."""
    def decorador(fn):
        DEFECTOS.append({"id": identificador, "clase": clase, "descripcion": descripcion, "paquete": paquete,
                         "esperado": tuple(esperado), "estado_minimo": estado_minimo, "aplicable": aplicable,
                         "detectable": detectable, "parcial": parcial, "base": base, "aplicar": fn})
        return fn
    return decorador


# --- Tercero -----------------------------------------------------------------------------------------------
@defecto("T01", "tercero", "NIT ausente", "listas", ["TERCERO_SIN_NIT"], ESTADO_NO_LISTO)
def _t01(spec, rng):
    spec["nit"] = None


@defecto("T02", "tercero", "Dígito de verificación incorrecto", "listas", ["NIT_DV_NO_COINCIDE"], ESTADO_NO_LISTO)
def _t02(spec, rng):
    spec["dv"] = rng.choice([d for d in "0123456789" if d != spec["dv"]])


# Parcial: con el módulo 11 de la DIAN, si el dígito de verificación es 1 el cambio de un dígito puede dar el mismo (resto 1 o 10).
@defecto("T03", "tercero", "NIT con un dígito cambiado", "listas", ["NIT_DV_NO_COINCIDE"], ESTADO_NO_LISTO,
         parcial=True)
def _t03(spec, rng):
    spec["nit"] = _cambiar_un_digito(spec["nit"], rng)


@defecto("T04", "tercero", "NIT con dos dígitos contiguos transpuestos", "listas", ["NIT_DV_NO_COINCIDE"], ESTADO_NO_LISTO,
         parcial=True)
def _t04(spec, rng):
    spec["nit"] = _transponer(spec["nit"], rng)


@defecto("T05", "tercero", "Razón social o nombre ausente", "listas", ["TERCERO_SIN_NOMBRE"], ESTADO_NO_LISTO)
def _t05(spec, rng):
    spec["razon_social"] = ""


@defecto("T06", "tercero", "NIT leído con baja confianza", "erp", ["CAMPO_CRITICO_CONFIANZA_BAJA"], ESTADO_LISTO_CON_ALERTAS)
def _t06(spec, rng):
    spec["_conf_nit"] = 0.5


# --- Personas relacionadas ---------------------------------------------------------------------------------
@defecto("P01", "persona", "Representante sin número de identificación", "listas", ["PERSONA_SIN_IDENTIFICACION"], ESTADO_NO_LISTO, _con_representantes)
def _p01(spec, rng):
    r = rng.choice(spec["reps"]); r["numero"] = ""


@defecto("P02", "persona", "Representante sin nombre", "listas", ["PERSONA_SIN_NOMBRE"], ESTADO_NO_LISTO, _con_representantes)
def _p02(spec, rng):
    r = rng.choice(spec["reps"]); r["nombre"] = ""


@defecto("P03", "persona", "Cédula de un representante con un dígito distinto entre el RUT y la cámara", "listas",
         ["CONFLICTO_IDENTIFICACION"], ESTADO_NO_LISTO, _con_representantes)
def _p03(spec, rng):
    r = rng.choice(spec["reps"]); r["numero_camara"] = _cambiar_un_digito(r["numero"], rng)


@defecto("P04", "persona", "Cédula de un representante con dos dígitos transpuestos entre el RUT y la cámara", "listas",
         ["CONFLICTO_IDENTIFICACION"], ESTADO_NO_LISTO, _con_representantes)
def _p04(spec, rng):
    r = rng.choice(spec["reps"]); r["numero_camara"] = _transponer(r["numero"], rng)


@defecto("P05", "persona", "Mismo número de cédula pero nombre distinto entre el RUT y la cámara", "listas",
         ["NOMBRE_DISTINTO_ENTRE_FUENTES"], ESTADO_LISTO_CON_ALERTAS, _con_representantes)
def _p05(spec, rng):
    r = rng.choice(spec["reps"]); r["nombre_camara"] = _nombre(rng)


@defecto("P06", "persona", "Representante omitido por el RUT, presente en la cámara (hay otros)", "listas",
         ["PERSONA_EN_UNA_SOLA_FUENTE"], ESTADO_LISTO_CON_ALERTAS, lambda s: _con_representantes(s, 2))
def _p06(spec, rng):
    rng.choice(spec["reps"])["en_rut"] = False


@defecto("P07", "persona", "Representante omitido por la cámara, presente en el RUT (hay otros)", "listas",
         ["PERSONA_EN_UNA_SOLA_FUENTE"], ESTADO_LISTO_CON_ALERTAS, lambda s: _con_representantes(s, 2))
def _p07(spec, rng):
    rng.choice(spec["reps"])["en_cc"] = False


@defecto("P08", "persona", "Único representante omitido por el RUT (la hoja 3 sale vacía)", "listas",
         ["PERSONA_EN_UNA_SOLA_FUENTE"], ESTADO_LISTO_CON_ALERTAS,
         lambda s: s["tipo"] == "juridica" and len(s["reps"]) == 1)
def _p08(spec, rng):
    spec["reps"][0]["en_rut"] = False


@defecto("P09", "persona", "Único representante omitido por la cámara (la tabla sale vacía)", "listas",
         ["PERSONA_EN_UNA_SOLA_FUENTE"], ESTADO_LISTO_CON_ALERTAS,
         lambda s: s["tipo"] == "juridica" and len(s["reps"]) == 1)
def _p09(spec, rng):
    spec["reps"][0]["en_cc"] = False


@defecto("P10", "persona", "Representante omitido en las dos fuentes", "listas", [], ESTADO_LISTO,
         lambda s: _con_representantes(s, 2), detectable=False)
def _p10(spec, rng):
    r = rng.choice(spec["reps"]); r["en_rut"] = False; r["en_cc"] = False


@defecto("P11", "persona", "Socio omitido por el RUT (las participaciones no suman 100 %)", "listas",
         ["PARTICIPACION_INCOMPLETA"], ESTADO_LISTO_CON_ALERTAS, lambda s: _con_socios(s) and len(s["socios"]) >= 2)
def _p11(spec, rng):
    spec["socios"].pop(rng.randrange(len(spec["socios"])))


@defecto("P12", "persona", "Socio con NIT cuyo dígito de verificación está mal", "listas", ["IDENTIFICACION_NO_VERIFICABLE"],
         ESTADO_NO_LISTO, lambda s: any(x["codigo"] == "31" for x in s["socios"]))
def _p12(spec, rng):
    socio = rng.choice([x for x in spec["socios"] if x["codigo"] == "31"])
    socio["dv"] = rng.choice([d for d in "0123456789" if d != socio["dv"]])


@defecto("P13", "persona", "Cédula de un socio con un dígito cambiado (una sola fuente, sin dígito de verificación)", "listas",
         [], ESTADO_LISTO, lambda s: any(x["codigo"] == "13" for x in s["socios"]), detectable=False)
def _p13(spec, rng):
    socio = rng.choice([x for x in spec["socios"] if x["codigo"] == "13"])
    socio["numero"] = _cambiar_un_digito(socio["numero"], rng)


@defecto("P14", "persona", "Tipo de documento no válido para un representante (tarjeta de identidad)", "listas",
         ["TIPO_DOCUMENTO_NO_VALIDO"], ESTADO_NO_LISTO, _con_representantes)
def _p14(spec, rng):
    rng.choice(spec["reps"])["tipo_doc"] = "12"


@defecto("P15", "persona", "Representante leído con baja confianza", "listas", ["CONFIANZA_BAJA"], ESTADO_LISTO_CON_ALERTAS, _con_representantes)
def _p15(spec, rng):
    r = rng.choice(spec["reps"]); r["conf_rut"] = 0.5; r["conf_cc"] = 0.5


@defecto("P16", "persona", "Tabla de representantes de la cámara ilegible", "listas", ["TABLA_REPRESENTANTES_NO_LEIDA"],
         ESTADO_LISTO_CON_ALERTAS, _con_representantes)
def _p16(spec, rng):
    spec["cc_tabla_ilegible"] = True


@defecto("P17", "persona", "RUT con solo la primera página", "listas", ["RUT_SIN_HOJA_REPRESENTANTES"], ESTADO_LISTO_CON_ALERTAS,
         lambda s: s["tipo"] == "juridica")
def _p17(spec, rng):
    spec["rut_hojas"] = 1


@defecto("P18", "persona", "Participaciones que suman más de 100 %", "listas", ["PARTICIPACION_SUPERA_100"], ESTADO_LISTO_CON_ALERTAS, _con_socios)
def _p18(spec, rng):
    spec["socios"][0]["porcentaje"] = round(spec["socios"][0]["porcentaje"] + 30, 2)


@defecto("P19", "persona", "Lista larga (10 representantes) con uno omitido por el RUT", "listas", ["PERSONA_EN_UNA_SOLA_FUENTE"],
         ESTADO_LISTO_CON_ALERTAS, lambda s: s["tipo"] == "juridica", base={"n_reps": 10})
def _p19(spec, rng):
    rng.choice(spec["reps"])["en_rut"] = False


# --- ERP ---------------------------------------------------------------------------------------------------
@defecto("E01", "erp", "Pago por transferencia sin certificación bancaria", "erp", ["TRANSFERENCIA_SIN_CUENTA"], ESTADO_NO_LISTO, _con_transferencia)
def _e01(spec, rng):
    spec["cuenta"] = None


@defecto("E02", "erp", "Correo electrónico ausente", "erp", ["CAMPO_AUSENTE"], ESTADO_LISTO_CON_ALERTAS)
def _e02(spec, rng):
    spec["correo"] = None


@defecto("E03", "erp", "Número de cuenta leído con baja confianza", "erp", ["CAMPO_CRITICO_CONFIANZA_BAJA"], ESTADO_LISTO_CON_ALERTAS, _con_transferencia)
def _e03(spec, rng):
    spec["conf_cuenta"] = 0.5


@defecto("E04", "erp", "Régimen ordinario y régimen simple a la vez (05 y 47)", "erp", ["REGLA_TRIBUTARIA_BLOQUEO"], ESTADO_NO_LISTO)
def _e04(spec, rng):
    spec["responsabilidades"] = tuple(sorted(set(spec["responsabilidades"]) | {"05", "47"}))


@defecto("E05", "erp", "Persona jurídica con el código 49 (no responsable de IVA)", "erp", ["REGLA_TRIBUTARIA_BLOQUEO"], ESTADO_NO_LISTO,
         lambda s: s["tipo"] == "juridica")
def _e05(spec, rng):
    spec["responsabilidades"] = tuple(sorted((set(spec["responsabilidades"]) - {"48"}) | {"49"}))


@defecto("E06", "erp", "Persona jurídica sin el código 42 (obligado a llevar contabilidad)", "erp", ["REGLA_TRIBUTARIA_ALERTA"],
         ESTADO_LISTO_CON_ALERTAS, lambda s: s["tipo"] == "juridica")
def _e06(spec, rng):
    spec["responsabilidades"] = tuple(sorted(set(spec["responsabilidades"]) - {"42"}))


@defecto("E07", "erp", "Titular de la cuenta distinto del tercero", "erp", ["TITULAR_CUENTA_NOMBRE_DISTINTO"], ESTADO_LISTO_CON_ALERTAS, _con_transferencia)
def _e07(spec, rng):
    spec["titular"] = f"EMPRESA SINTETICA {rng.choice(APELLIDOS)} {rng.choice(APELLIDOS)} LTDA"


@defecto("E08", "erp", "Identificación del titular de la cuenta distinta del NIT del tercero", "erp", ["TITULAR_CUENTA_IDENTIFICACION_DISTINTA"],
         ESTADO_NO_LISTO, _con_transferencia)
def _e08(spec, rng):
    spec["id_titular"] = _cambiar_un_digito(spec["nit"], rng)


@defecto("E09", "erp", "Número de cuenta con un dígito cambiado (una sola fuente)", "erp", [], ESTADO_LISTO, _con_transferencia, detectable=False)
def _e09(spec, rng):
    spec["cuenta"] = _cambiar_un_digito(spec["cuenta"], rng)


@defecto("E10", "erp", "Medio de pago sin registrar", "erp", ["CAMPO_AUSENTE"], ESTADO_LISTO_CON_ALERTAS)
def _e10(spec, rng):
    spec["medio_pago"] = None


# ---------------------------------------------------------------------
# Generación del conjunto
# ---------------------------------------------------------------------
def _verdad(spec):
    """Verdad del caso ANTES del defecto: las personas que de verdad existen y su identificación."""
    return {"personas": [r["numero"] for r in spec["reps"]] + [s["numero"] for s in spec["socios"]]}


def _aplicar_numeros_de_camara(spec):
    """Los defectos P03-P05 cambian lo que ve la cámara; se pasan al caso materializado."""
    for r in spec["reps"]:
        if "numero_camara" in r or "nombre_camara" in r:
            r["_camara"] = {"numero": r.get("numero_camara", r["numero"]), "nombre": r.get("nombre_camara", r["nombre"])}


def construir_conjunto(semilla, n_limpios, n_por_defecto):
    rng = random.Random(semilla)
    casos, indice = [], 0
    for _ in range(n_limpios):
        indice += 1
        spec = especificacion_limpia(rng)
        casos.append({"id": f"SEM-{indice:05d}", "tipo": "limpio", "defecto": None, "spec": spec, "verdad": _verdad(spec)})
    for d in DEFECTOS:
        intentos = 0
        generados = 0
        while generados < n_por_defecto and intentos < n_por_defecto * 200:
            intentos += 1
            base = d.get("base") or {}
            spec = especificacion_limpia(rng, n_reps=base.get("n_reps"))
            if not d["aplicable"](spec):
                continue
            verdad = _verdad(spec)
            d["aplicar"](spec, rng)
            indice += 1
            generados += 1
            casos.append({"id": f"SEM-{indice:05d}", "tipo": "defecto", "defecto": d["id"], "spec": spec, "verdad": verdad})
    return casos


def tramite_del_caso(caso):
    spec = copy.deepcopy(caso["spec"])
    # Defectos que cambian lo que ve la cámara de comercio respecto del RUT
    cambios_camara = {r["numero"]: r for r in spec["reps"] if "numero_camara" in r or "nombre_camara" in r}
    nit_original = spec["nit"]
    conf_nit = spec.pop("_conf_nit", None)
    tramite = materializar(spec, int(caso["id"].split("-")[1]))
    if cambios_camara and tramite["cc_resultado"]:
        for rep in tramite["cc_resultado"]["representantes"]:
            fila = cambios_camara.get(rep.get("numero_identificacion"))
            if fila:
                if "numero_camara" in fila:
                    rep["numero_identificacion"] = fila["numero_camara"]
                if "nombre_camara" in fila:
                    rep["nombre"] = fila["nombre_camara"].title()
    if conf_nit is not None and nit_original:
        tramite["rut_resultado"]["campos"]["nit"]["confianza"] = conf_nit
    return tramite


# ---------------------------------------------------------------------
# Evaluación
# ---------------------------------------------------------------------
def _codigos(paquete):
    return {a["codigo"] for a in paquete["alertas"]}


def evaluar_caso(caso):
    tramite = tramite_del_caso(caso)
    paquetes = {"listas": construir_paquete_listas(tramite), "erp": construir_paquete_erp(tramite)}
    ids_presentes = {p["numero_identificacion"] for p in paquetes["listas"]["personas_relacionadas"] if p["numero_identificacion"]}
    verdad = caso["verdad"]["personas"]
    recall = (sum(1 for n in verdad if n in ids_presentes) / len(verdad)) if verdad else None
    resultado = {"id": caso["id"], "tipo": caso["tipo"], "defecto": caso["defecto"],
                 "estado_listas": paquetes["listas"]["estado"], "estado_erp": paquetes["erp"]["estado"],
                 "alertas_listas": sorted(_codigos(paquetes["listas"])), "alertas_erp": sorted(_codigos(paquetes["erp"])),
                 "recall_personas": recall, "personas_verdad": len(verdad)}
    if caso["tipo"] == "limpio":
        resultado["falsa_alarma"] = paquetes["listas"]["estado"] != ESTADO_LISTO or paquetes["erp"]["estado"] != ESTADO_LISTO
        return resultado
    d = next(x for x in DEFECTOS if x["id"] == caso["defecto"])
    paquete = paquetes[d["paquete"]]
    codigos = _codigos(paquete)
    detectado = bool(codigos & set(d["esperado"])) and ORDEN_ESTADO[paquete["estado"]] >= ORDEN_ESTADO[d["estado_minimo"]]
    resultado.update({"detectable": d["detectable"], "detectado": detectado,
                      "paso_como_listo": paquete["estado"] == ESTADO_LISTO,
                      "estado_del_paquete": paquete["estado"], "alertas_del_paquete": sorted(codigos)})
    return resultado


def evaluar(casos):
    resultados = [evaluar_caso(c) for c in casos]
    limpios = [r for r in resultados if r["tipo"] == "limpio"]
    defectos = [r for r in resultados if r["tipo"] == "defecto"]
    por_defecto = {}
    for d in DEFECTOS:
        filas = [r for r in defectos if r["defecto"] == d["id"]]
        n = len(filas)
        det = sum(1 for r in filas if r["detectado"])
        listos = sum(1 for r in filas if r["paso_como_listo"])
        recalls = [r["recall_personas"] for r in filas if r["recall_personas"] is not None]
        por_defecto[d["id"]] = {
            "descripcion": d["descripcion"], "clase": d["clase"], "paquete": d["paquete"], "detectable": d["detectable"],
            "parcial": d["parcial"], "esperado": list(d["esperado"]), "casos": n, "detectados": det,
            "tasa_deteccion": round(det / n, 4) if n else None, "pasaron_como_listo": listos,
            "recall_personas_medio": round(sum(recalls) / len(recalls), 4) if recalls else None,
        }
    detectables = [r for r in defectos if r["detectable"] and not next(d for d in DEFECTOS if d["id"] == r["defecto"])["parcial"]]
    ciegos = [r for r in defectos if not r["detectable"]]
    parciales = [r for r in defectos if next(d for d in DEFECTOS if d["id"] == r["defecto"])["parcial"]]
    resumen = {
        "casos_limpios": len(limpios), "casos_con_defecto": len(defectos),
        "falsas_alarmas": sum(1 for r in limpios if r["falsa_alarma"]),
        "tasa_falsas_alarmas": round(sum(1 for r in limpios if r["falsa_alarma"]) / len(limpios), 4) if limpios else None,
        "rendimiento_primer_intento_en_limpios": round(1 - sum(1 for r in limpios if r["falsa_alarma"]) / len(limpios), 4) if limpios else None,
        "omisiones_silenciosas_detectables": sum(1 for r in detectables if not r["detectado"]),
        "casos_detectables": len(detectables),
        "defectos_detectables_que_pasaron_como_listo": sum(1 for r in detectables if r["paso_como_listo"]),
        "casos_parcialmente_detectables": len(parciales),
        "parciales_detectados": sum(1 for r in parciales if r["detectado"]),
        "casos_indetectables_por_diseno": len(ciegos),
        "indetectables_que_pasaron_como_listo": sum(1 for r in ciegos if r["paso_como_listo"]),
        "recall_personas_en_limpios": round(sum(r["recall_personas"] for r in limpios if r["recall_personas"] is not None) /
                                            max(1, sum(1 for r in limpios if r["recall_personas"] is not None)), 4) if limpios else None,
    }
    return {"resumen": resumen, "por_defecto": por_defecto, "resultados": resultados}


def informe_markdown(evaluacion, semilla):
    r = evaluacion["resumen"]
    lineas = [f"# Resultados de los casos sembrados (semilla {semilla})", "",
              f"- Casos limpios: {r['casos_limpios']}; falsas alarmas: {r['falsas_alarmas']} ({100 * (r['tasa_falsas_alarmas'] or 0):.1f} %).",
              f"- Casos con defecto: {r['casos_con_defecto']} ({r['casos_detectables']} detectables, "
              f"{r['casos_parcialmente_detectables']} parcialmente detectables, {r['casos_indetectables_por_diseno']} indetectables por diseño).",
              f"- **Omisiones silenciosas en defectos detectables: {r['omisiones_silenciosas_detectables']}** "
              f"(salieron como LISTO: {r['defectos_detectables_que_pasaron_como_listo']}).",
              f"- Indetectables por diseño que salieron como LISTO: {r['indetectables_que_pasaron_como_listo']} de "
              f"{r['casos_indetectables_por_diseno']}.", "",
              "| Id | Defecto | Paquete | Casos | Detectados | Tasa | Como LISTO | Recall de personas |", "|---|---|---|---|---|---|---|---|"]
    for identificador, d in evaluacion["por_defecto"].items():
        etiqueta = "no detectable por diseño" if not d["detectable"] else ("parcial" if d["parcial"] else "")
        tasa = "—" if d["tasa_deteccion"] is None else f"{100 * d['tasa_deteccion']:.0f} %"
        rec = "—" if d["recall_personas_medio"] is None else f"{100 * d['recall_personas_medio']:.0f} %"
        lineas.append(f"| {identificador} | {d['descripcion']}{' (' + etiqueta + ')' if etiqueta else ''} | {d['paquete']} | {d['casos']} | "
                      f"{d['detectados']} | {tasa} | {d['pasaron_como_listo']} | {rec} |")
    return "\n".join(lineas) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--semilla", type=int, default=7)
    ap.add_argument("--limpios", type=int, default=200)
    ap.add_argument("--por-defecto", type=int, default=25)
    ap.add_argument("--salida", default=None, help="carpeta donde guardar el informe (json, csv y md)")
    args = ap.parse_args(argv)
    casos = construir_conjunto(args.semilla, args.limpios, args.por_defecto)
    evaluacion = evaluar(casos)
    texto = informe_markdown(evaluacion, args.semilla)
    print(texto)
    if args.salida:
        os.makedirs(args.salida, exist_ok=True)
        base = os.path.join(args.salida, f"casos_sembrados_semilla{args.semilla}")
        with open(base + ".json", "w", encoding="utf-8") as f:
            json.dump({"resumen": evaluacion["resumen"], "por_defecto": evaluacion["por_defecto"]}, f, ensure_ascii=False, indent=2)
        with open(base + ".md", "w", encoding="utf-8") as f:
            f.write(texto)
        with open(base + ".csv", "w", encoding="utf-8", newline="") as f:
            columnas = ["id", "tipo", "defecto", "estado_listas", "estado_erp", "detectado", "paso_como_listo", "recall_personas", "alertas_del_paquete"]
            w = csv.DictWriter(f, fieldnames=columnas, extrasaction="ignore")
            w.writeheader()
            for r in evaluacion["resultados"]:
                w.writerow({**r, "alertas_del_paquete": ";".join(r.get("alertas_del_paquete", []))})
    return 0


if __name__ == "__main__":
    sys.exit(main())
