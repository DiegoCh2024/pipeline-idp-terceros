# -*- coding: utf-8 -*-
"""
Escenarios de alerta y de aprobación con casos sembrados (revisión de la asesora, R12; comentarios 59, 60, 106 y 117).

Con la versión 1 del prototipo, sin cambiar reglas, cada escenario recorre el portal y el cierre completos (módulo 1 y
modulo7.procesar_cierre_completo, como tests/test_aprobacion_y_paquetes.py) con documentos sintéticos del generador (semilla 41, 30
personas jurídicas y 30 naturales, flujo de gestión interna, como el Apéndice H). El defecto se aplica a la salida del extractor,
antes de las comprobaciones del portal, de modo que el portal, los paquetes y el módulo 4 lo ven como si el documento lo trajera.
Si el portal no deja continuar (una carga que devuelve ❌), la decisión es «rechazo en la carga»; además se registra qué habría
decidido el cierre si se invocara directamente, porque la función se puede llamar sin la interfaz.

Para cada escenario, tipo de persona y medio de pago se informa: si la alerta de confianza se activa (un campo crítico o una persona
leídos con confianza menor que paquetes.umbral_confianza_persona), el estado de cada paquete, el puntaje, la decisión y la regla que
la produce. Escenarios: los del Apéndice H (limpios y un defecto a la vez) y los errores críticos con confianza alta y baja (número
de cuenta equivocado; cédula de un representante equivocada en una fuente y en las dos; NIT alterado con dígito de verificación
válido; socios omitidos), más un control de la lista simulada. Es una tasa por escenario construido, no una tasa de la operación.

El ERP y el repositorio documental van a una carpeta temporal; el informe no trae NIT, nombres ni números.

Uso:
    python scripts/evaluacion/escenarios_alerta_aprobacion.py [--salida resultados/escenarios_alerta_aprobacion]   (.md y .json)
"""
import argparse
import copy
import functools
import io
import json
import os
import statistics
import subprocess
import sys
import tempfile
import types
from collections import Counter

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.join(os.environ.get("IDP_CODIGO") or RAIZ, "src"))
import idp_terceros  # noqa: E402,F401  el prototipo queda fijado en la copia evaluada (IDP_CODIGO) aunque otro script agregue después su src/
sys.path.insert(0, os.path.join(RAIZ, "scripts"))
ETIQUETA = "evaluacion-congelada"
SEMILLA, CANTIDAD = 41, 30
CONFIANZA_ALTA, CONFIANZA_BAJA = 0.95, 0.5
ALERTAS_DE_CONFIANZA = {"CAMPO_CRITICO_CONFIANZA_BAJA", "CONFIANZA_BAJA"}
NOMBRE_EN_LA_LISTA = "PERSONA DE PRUEBA COMPLIANCE"     # el nombre ficticio de la lista simulada (modulo4)


# ---------------------------------------------------------------------------------------------------------------- reglas
def regla(resultado_modulo4):
    """Regla de decidir_enrutamiento que produjo la decisión, en el orden en que el módulo 4 las aplica."""
    enr = resultado_modulo4.get("enrutamiento") or {}
    if (resultado_modulo4.get("compliance") or {}).get("coincidencia"):
        return "coincidencia en la lista simulada"
    if enr.get("revision_humana_obligatoria"):
        return "revisión obligatoria"
    if enr.get("motivos_paquetes"):
        return "condición de los paquetes"
    if enr.get("decision") == "aprobacion_automatica":
        return "todas las condiciones"
    return "puntaje bajo el umbral"


def alerta_de_confianza(paquetes):
    return any(a.get("codigo") in ALERTAS_DE_CONFIANZA for p in (paquetes or {}).values() for a in p.get("alertas") or [])


def nit_con_dv_valido(nit):
    """El NIT con el penúltimo dígito cambiado y el dígito de verificación que le corresponde: un NIT válido, pero otro."""
    from idp_terceros.rut import calcular_dv_nit
    i = len(nit) - 2
    nuevo = nit[:i] + str((int(nit[i]) + 1) % 10) + nit[i + 1:]
    return nuevo, str(calcular_dv_nit(nuevo))


def _otro_numero(numero):
    return numero[:-1] + str((int(numero[-1]) + 1) % 10)


# ---------------------------------------------------------------------------------------------------------------- defectos
# Cada defecto es una fábrica: devuelve, por trámite, las funciones que alteran el resultado de cada extractor (rut, camara, banco).
def _sin_defecto():
    return {}


def _campo(resultado, nombre, valor=None, confianza=None):
    campo = resultado["campos"].setdefault(nombre, {"valor": None, "categoria": "A", "confianza": 0.9})
    if valor is not None:
        campo["valor"] = valor
    if confianza is not None:
        campo["confianza"] = confianza


def _nit_en_la_camara():
    return {"camara": lambda c: _campo(c, "nit", "999999999")}


def _razon_social_en_la_camara():
    return {"camara": lambda c: _campo(c, "razon_social", "OTRA EMPRESA DISTINTA LTDA")}


def _titular_distinto():
    return {"banco": lambda b: _campo(b, "nombre_titular", "TITULAR TOTALMENTE DISTINTO")}


def _cuenta_equivocada(confianza=None):
    return lambda: {"banco": lambda b: _campo(b, "numero_cuenta", "000000000000", confianza)}


def _cedulas_del_rut():
    def rut(r):
        for rep in r.get("representantes") or []:
            rep["numero_identificacion"] = "10000000"
    return {"rut": rut}


def _socios_omitidos():
    return {"rut": lambda r: r.update(socios=[])}


def _cedula_en_la_camara(confianza=None):
    def fabrica():
        def camara(c):
            reps = [x for x in c.get("representantes") or [] if x.get("numero_identificacion")]
            if reps:
                reps[0]["numero_identificacion"] = _otro_numero(reps[0]["numero_identificacion"])
                if confianza is not None:
                    reps[0]["confianza"] = confianza
        return {"camara": camara}
    return fabrica


def _cedula_en_las_dos(confianza=None):
    def fabrica():
        estado = {}

        def rut(r):
            reps = [x for x in r.get("representantes") or [] if x.get("numero_identificacion")]
            if reps:
                estado["original"] = reps[0]["numero_identificacion"]
                estado["nuevo"] = _otro_numero(estado["original"])
                reps[0]["numero_identificacion"] = estado["nuevo"]
                if confianza is not None:
                    reps[0]["confianza"] = confianza

        def camara(c):
            for x in c.get("representantes") or []:
                if estado and x.get("numero_identificacion") == estado["original"]:
                    x["numero_identificacion"] = estado["nuevo"]
                    if confianza is not None:
                        x["confianza"] = confianza
        return {"rut": rut, "camara": camara}
    return fabrica


def _nit_alterado(confianza=None):
    def fabrica():
        def rut(r):
            nuevo, dv = nit_con_dv_valido(r["campos"]["nit"]["valor"])
            _campo(r, "nit", nuevo, confianza)
            _campo(r, "dv", dv)
        return {"rut": rut}
    return fabrica


def _nombre_en_la_lista():
    return {"rut": lambda r: _campo(r, "razon_social" if "razon_social" in r["campos"] else "nombre_completo", NOMBRE_EN_LA_LISTA)}


J, N = ("juridica",), ("natural",)
AMBOS_TIPOS = ("juridica", "natural")
AMBOS_MEDIOS = ("transferencia", "tarjeta_credito")
T = ("transferencia",)
LECTURA = "de lectura"
ESCENARIOS = [
    # grupo, id, nombre, tipos, medios, confianza, fábrica
    ("Apéndice H: limpios", "limpio", "Sin defecto", AMBOS_TIPOS, AMBOS_MEDIOS, "—", _sin_defecto),
    ("Apéndice H: un defecto", "nit_camara", "NIT distinto en la cámara", J, AMBOS_MEDIOS, LECTURA, _nit_en_la_camara),
    ("Apéndice H: un defecto", "razon_social", "Razón social distinta en la cámara", J, AMBOS_MEDIOS, LECTURA,
     _razon_social_en_la_camara),
    ("Apéndice H: un defecto", "titular", "Titular de la cuenta distinto", J, T, LECTURA, _titular_distinto),
    ("Apéndice H: un defecto", "cuenta", "Número de cuenta equivocado", J, T, LECTURA, _cuenta_equivocada()),
    ("Apéndice H: un defecto", "cedulas_rut", "Cédulas de los representantes equivocadas en el RUT", J, AMBOS_MEDIOS, LECTURA,
     _cedulas_del_rut),
    ("Apéndice H: un defecto", "socios", "Socios omitidos en el RUT", J, AMBOS_MEDIOS, "—", _socios_omitidos),
    ("Errores críticos", "cuenta_lectura", "Número de cuenta equivocado", AMBOS_TIPOS, T, LECTURA, _cuenta_equivocada()),
    ("Errores críticos", "cuenta_alta", "Número de cuenta equivocado", AMBOS_TIPOS, T, "alta (0,95)",
     _cuenta_equivocada(CONFIANZA_ALTA)),
    ("Errores críticos", "cedula_una", "Cédula de un representante equivocada en la cámara (una fuente)", J, AMBOS_MEDIOS,
     LECTURA, _cedula_en_la_camara()),
    ("Errores críticos", "cedula_una_baja", "Cédula de un representante equivocada en la cámara (una fuente)", J, AMBOS_MEDIOS,
     "baja (0,5)", _cedula_en_la_camara(CONFIANZA_BAJA)),
    ("Errores críticos", "cedula_dos", "Cédula de un representante equivocada en el RUT y en la cámara (las dos)", J,
     AMBOS_MEDIOS, LECTURA, _cedula_en_las_dos()),
    ("Errores críticos", "cedula_dos_baja", "Cédula de un representante equivocada en el RUT y en la cámara (las dos)", J,
     AMBOS_MEDIOS, "baja (0,5)", _cedula_en_las_dos(CONFIANZA_BAJA)),
    ("Errores críticos", "nit_dv", "NIT alterado con dígito de verificación válido, en el RUT", AMBOS_TIPOS, AMBOS_MEDIOS,
     LECTURA, _nit_alterado()),
    ("Errores críticos", "nit_dv_baja", "NIT alterado con dígito de verificación válido, en el RUT", AMBOS_TIPOS, AMBOS_MEDIOS,
     "baja (0,5)", _nit_alterado(CONFIANZA_BAJA)),
    ("Control de la lista simulada", "lista", "Nombre del tercero igual al de la lista simulada", N, ("tarjeta_credito",), "—",
     _nombre_en_la_lista),
]


# ---------------------------------------------------------------------------------------------------------------- ejecución
def _congelado():
    """El código que se importa (IDP_CODIGO o el repositorio) es el de la etiqueta de la versión 1."""
    codigo = os.environ.get("IDP_CODIGO") or RAIZ
    r = subprocess.run(["git", "-C", codigo, "diff", "--quiet", ETIQUETA, "--", "src", "config", "Pipeline_IDP_Terceros.ipynb"])
    return r.returncode == 0


class Banco:
    """Corre trámites por el portal y el cierre con el ERP y el repositorio en una carpeta temporal, y con los extractores
    envueltos: el resultado real se calcula una vez por archivo y cada corrida recibe una copia con el defecto del escenario."""

    def __init__(self, carpeta):
        from idp_terceros import modulo1, modulo5, modulo7
        self.m1, self.m5, self.m7 = modulo1, modulo5, modulo7
        self.cache, self.defecto, self.anteriores = {}, {}, {}
        self.carpeta = carpeta
        self._parchar("RUTA_BASE_DATOS_ERP", modulo5, os.path.join(carpeta, "erp.db"))
        self._parchar("RUTA_BASE_REPOSITORIO", modulo1, os.path.join(carpeta, "repositorio"))
        self._parchar("_conexion_erp_hilo", modulo7, lambda: modulo5.conectar_erp(":memory:"))
        for nombre, atributo in (("rut", "extraer_rut"), ("camara", "extraer_camara_comercio"),
                                 ("banco", "extraer_certificacion_bancaria")):
            self._parchar(atributo, modulo1, self._envolver(nombre, getattr(modulo1, atributo)))

    def _parchar(self, atributo, modulo, valor):
        self.anteriores[(modulo, atributo)] = getattr(modulo, atributo)
        setattr(modulo, atributo, valor)

    def restaurar(self):
        for (modulo, atributo), valor in self.anteriores.items():
            setattr(modulo, atributo, valor)

    def _envolver(self, nombre, real):
        @functools.wraps(real)
        def extractor(ruta, **kw):
            clave = (nombre, ruta, tuple(sorted((k, repr(v)) for k, v in kw.items() if k != "fecha_referencia")))
            if clave not in self.cache:
                self.cache[clave] = real(ruta, **kw)
            resultado = copy.deepcopy(self.cache[clave])
            if self.defecto.get(nombre):
                self.defecto[nombre](resultado)
            return resultado
        return extractor

    def correr(self, verdad, carpeta_docs, tipo, medio, fabrica):
        m1, m7 = self.m1, self.m7
        self.defecto = fabrica()
        m1.generar_invitacion(verdad["nit"], tipo, "ref", "proveedor", None, m1.FLUJO_GESTION_INTERNA, "Analista", None)
        codigo = list(m1.TRAMITES)[-1]
        m1.abrir_tramite_ui(codigo)

        def archivo(clave):
            return types.SimpleNamespace(name=os.path.join(carpeta_docs, verdad["archivos"][clave]))

        corte = None
        if str(m1.cargar_rut(codigo, archivo("rut"))[0]).startswith("❌"):
            corte = "RUT"
        if corte is None and tipo == "juridica" and str(m1.cargar_camara_comercio(codigo, archivo("camara"))[0]).startswith("❌"):
            corte = "cámara de comercio"
        if corte is None:
            m1.seleccionar_medio_pago(codigo, medio)
            if medio == "transferencia" and str(
                    m1.cargar_certificacion_bancaria(codigo, archivo("certificacion_bancaria"))[0]).startswith("❌"):
                corte = "certificación bancaria"
        r = m7.procesar_cierre_completo(codigo, "Analista", "Cargo", True, True, "contrato", None)
        self.defecto = {}
        t = m1.TRAMITES[codigo]
        m4 = t.get("resultado_modulo4") or {}
        fila = {"corte": corte, "error_de_cierre": "error" in r,
                "score": ((m4.get("score_extraccion") or {}).get("score")),
                "estado_listas": ((r.get("paquetes") or {}).get("listas") or {}).get("estado"),
                "estado_erp": ((r.get("paquetes") or {}).get("erp") or {}).get("estado"),
                "alerta_confianza": alerta_de_confianza(r.get("paquetes")),
                "codigos": sorted({a["codigo"] for p in (r.get("paquetes") or {}).values() for a in p.get("alertas") or []}),
                "coincidencia_lista": bool((m4.get("compliance") or {}).get("coincidencia"))}
        decision_cierre = "no se puede cerrar" if "error" in r else (r.get("revision") or {}).get("decision")
        regla_cierre = "faltan documentos o un documento no apto" if "error" in r else regla(m4)
        if corte:
            fila.update(decision="rechazo en la carga", regla=f"el portal no deja continuar ({corte})",
                        cierre_directo=decision_cierre, regla_cierre_directo=regla_cierre,
                        score=None, estado_listas=None, estado_erp=None, alerta_confianza=False, codigos=[])
        else:
            fila.update(decision=decision_cierre, regla=regla_cierre)
        return fila


def _generar(carpeta, tipo):
    import generar_documentos_sinteticos as gen
    return gen.generar(SEMILLA, CANTIDAD, carpeta, tipo=tipo)


def resumir(filas):
    puntajes = [f["score"] for f in filas if f["score"] is not None]
    return {"n": len(filas), "alerta_confianza": sum(f["alerta_confianza"] for f in filas),
            "estado_listas": dict(Counter(f["estado_listas"] or "sin paquete" for f in filas)),
            "estado_erp": dict(Counter(f["estado_erp"] or "sin paquete" for f in filas)),
            "puntaje": ({"minimo": min(puntajes), "mediana": statistics.median(puntajes), "maximo": max(puntajes)}
                        if puntajes else None),
            "decision": dict(Counter(f["decision"] for f in filas)), "regla": dict(Counter(f["regla"] for f in filas)),
            "cierre_directo": dict(Counter(f"{DECISIONES.get(f['cierre_directo'], f['cierre_directo'])} "
                                           f"({f['regla_cierre_directo']})" for f in filas if f.get("cierre_directo"))),
            "alertas": dict(Counter(c for f in filas for c in f["codigos"])),
            "coincidencias_lista": sum(f["coincidencia_lista"] for f in filas)}


def calcular():
    from idp_terceros import modulo4
    salida = {"codigo_congelado": _congelado(), "semilla": SEMILLA, "cantidad_por_tipo": CANTIDAD,
              "umbral": modulo4.UMBRAL_APROBACION_AUTOMATICA,
              "estados_paquete_permitidos": list(modulo4.ESTADOS_PAQUETE_QUE_PERMITEN_APROBACION_AUTOMATICA),
              "pesos": {"confianza": modulo4.PESO_CONFIANZA_OCR, "completitud": modulo4.PESO_COMPLETITUD,
                        "cruce": modulo4.PESO_CRUCE_MODULO_3},
              "lista_simulada": {"nits": len(modulo4.LISTA_RESTRICTIVA_SIMULADA_NIT),
                                 "nombres": len(modulo4.LISTA_RESTRICTIVA_SIMULADA_NOMBRES)},
              "escenarios": []}
    with tempfile.TemporaryDirectory() as tmp:
        docs = {}
        for tipo in AMBOS_TIPOS:
            carpeta = os.path.join(tmp, "docs_" + tipo)
            os.makedirs(carpeta)
            docs[tipo] = (carpeta, _generar(carpeta, tipo))
        salida["nits_sinteticos_en_la_lista"] = sum(v["nit"] in modulo4.LISTA_RESTRICTIVA_SIMULADA_NIT
                                                     for _, vs in docs.values() for v in vs)
        banco = Banco(tmp)
        try:
            for grupo, ident, nombre, tipos, medios, confianza, fabrica in ESCENARIOS:
                for tipo in tipos:
                    carpeta, verdades = docs[tipo]
                    for medio in medios:
                        filas = [banco.correr(v, carpeta, tipo, medio, fabrica) for v in verdades]
                        salida["escenarios"].append(dict(resumir(filas), grupo=grupo, id=ident, nombre=nombre, tipo=tipo,
                                                         medio=medio, confianza=confianza))
        finally:
            banco.restaurar()
    return salida


# ---------------------------------------------------------------------------------------------------------------- informe
ESTADOS = {"LISTO": "listo", "LISTO_CON_ALERTAS": "con alertas", "NO_LISTO": "no listo", "sin paquete": "sin paquete"}
DECISIONES = {"aprobacion_automatica": "aprobado solo", "revision_humana": "revisión", "rechazo en la carga": "rechazo en la carga",
              "no se puede cerrar": "no se puede cerrar"}
MEDIOS = {"transferencia": "transferencia", "tarjeta_credito": "tarjeta"}
TIPOS = {"juridica": "jurídica", "natural": "natural"}


def _conteo(d, nombres=None):
    return ", ".join(f"{k} {(nombres or {}).get(c, c)}" for c, k in sorted(d.items(), key=lambda x: -x[1]))


def _num(x):
    """Un decimal, redondeo hacia arriba en el 5 (88,35 da 88,4, como el Apéndice H)."""
    from decimal import ROUND_HALF_UP, Decimal
    return str(Decimal(str(x)).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)).replace(".", ",")


def _dec(x):
    return str(x).replace(".", ",")


def _condicion(e):
    """La condición que define una fila: el error, la confianza, el tipo de persona y el medio de pago. Una fila sin esos datos
    (las de las pruebas) se identifica por su escenario."""
    return (e.get("nombre", e["id"]), e.get("tipo"), e.get("medio"), e.get("confianza"))


def condiciones_distintas(con_error):
    """Las filas con un error, sin repetir una condición. Dos escenarios pueden aplicar la misma: el número de cuenta equivocado
    con la confianza de lectura, en persona jurídica con transferencia, está en el grupo del Apéndice H (cuenta) y en el de los
    errores críticos (cuenta_lectura). Se conserva la primera y se registra la repetida; si las dos no dieron el mismo resultado,
    no se cuenta en silencio (verificación externa del borrador 130, punto 1)."""
    unicas, repetidas = {}, []
    for e in con_error:
        primera = unicas.setdefault(_condicion(e), e)
        if primera is e:
            continue
        if (primera["n"], primera["decision"], primera.get("regla")) != (e["n"], e["decision"], e.get("regla")):
            raise ValueError(f"el escenario {e['id']} repite la condición de {primera['id']} con otro resultado")
        repetidas.append({"id": e["id"], "repite": primera["id"], "nombre": e.get("nombre"), "tipo": e.get("tipo"),
                          "medio": e.get("medio"), "confianza": e.get("confianza")})
    return list(unicas.values()), repetidas


def _detenidos(filas):
    detenidos = Counter()
    for e in filas:
        for regla_, k in (e.get("regla") or {}).items():
            if regla_ != "todas las condiciones":
                detenidos[regla_] += k
    return detenidos


def proporcion_aprobadas(escenarios):
    """Proporción de combinaciones con un error (escenario, tipo de persona y medio de pago) en las que la regla aprueba solo al
    menos un trámite, y su equivalente en trámites. Los trámites de una combinación salen del mismo generador y no son
    observaciones independientes (correcciones finales de la asesora, comentario 84). Las claves «combinaciones» cuentan las
    filas ejecutadas; las «condiciones», las condiciones distintas, con la repetida contada una vez (la que cita la tesis desde
    el borrador 131)."""
    con_error = [e for e in escenarios if e["id"] not in ("limpio", "lista")]
    aprobadas = [e for e in con_error if e["decision"].get("aprobacion_automatica")]
    por_combinacion = {e["n"] for e in con_error}
    unicas, repetidas = condiciones_distintas(con_error)
    unicas_aprobadas = [e for e in unicas if e["decision"].get("aprobacion_automatica")]
    return {"combinaciones": len(con_error), "combinaciones_aprobadas": len(aprobadas),
            "porcentaje": f"{100 * len(aprobadas) / len(con_error):.1f}".replace(".", ","),
            "tramites": sum(e["n"] for e in con_error),
            "tramites_aprobados": sum(e["decision"].get("aprobacion_automatica", 0) for e in con_error),
            "tramites_por_combinacion": por_combinacion.pop() if len(por_combinacion) == 1 else None,
            "decision_uniforme": all(len(e["decision"]) == 1 for e in con_error),
            "condiciones": len(unicas), "condiciones_aprobadas": len(unicas_aprobadas),
            "porcentaje_condiciones": f"{100 * len(unicas_aprobadas) / len(unicas):.1f}".replace(".", ","),
            "tramites_condiciones": sum(e["n"] for e in unicas),
            "tramites_aprobados_condiciones": sum(e["decision"].get("aprobacion_automatica", 0) for e in unicas),
            "repetidas": repetidas, "detenidos_condiciones": dict(_detenidos(unicas))}


def informe_md(r):
    si = lambda b: "sí" if b else "no"  # noqa: E731
    p = r["pesos"]
    t = ["# Escenarios de alerta y de aprobación con casos sembrados", "",
         f"Versión 1 del prototipo (código igual a la etiqueta {ETIQUETA}: {si(r['codigo_congelado'])}), sin cambiar reglas. "
         f"Documentos sintéticos del generador (semilla {r['semilla']}, {r['cantidad_por_tipo']} personas jurídicas y "
         f"{r['cantidad_por_tipo']} naturales), flujo de gestión interna; cada trámite recorre el portal y el cierre completos y el "
         "defecto se aplica a la salida del extractor. **Es una tasa por escenario construido, no una tasa de la operación**: muestra "
         "qué decide la regla ante cada error, no con qué frecuencia ocurren esos errores.", "",
         f"Regla de aprobación automática: sin coincidencia en la lista simulada, sin motivo de revisión obligatoria, puntaje de "
         f"extracción mayor o igual a {r['umbral']} % y los dos paquetes en estado {', '.join(r['estados_paquete_permitidos'])}. "
         f"Pesos del puntaje: {_dec(p['confianza'])} para la confianza de los campos, {_dec(p['completitud'])} para la "
         f"completitud y {_dec(p['cruce'])} para el cruce entre documentos (config/parametros.yaml; registrados en "
         "docs/inventario.yaml).", "",
         "## Cómo se simula la lista restrictiva", "",
         f"El módulo 4 consulta una lista fija de prueba con {r['lista_simulada']['nits']} NIT y {r['lista_simulada']['nombres']} "
         "nombre ficticios (LISTA_RESTRICTIVA_SIMULADA_NIT y LISTA_RESTRICTIVA_SIMULADA_NOMBRES): compara el NIT del RUT y el nombre "
         "del tercero y de sus representantes. Ningún NIT sintético de estos escenarios está en la lista "
         f"({r['nits_sinteticos_en_la_lista']} coincidencias), así que «sin coincidencia en listas» se cumple por construcción; el "
         "escenario de control muestra que la regla sí actúa cuando el nombre coincide.", "",
         "## Resultados por escenario", "",
         "| Escenario | Confianza | Persona | Pago | n | Alerta de confianza | Paquete para listas | Paquete para el ERP | "
         "Puntaje (mediana) | Decisión | Regla |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    grupo = None
    for e in r["escenarios"]:
        if e["grupo"] != grupo:
            grupo = e["grupo"]
            t.append(f"| **{grupo}** | | | | | | | | | | |")
        pu = _num(e["puntaje"]["mediana"]) if e["puntaje"] else "—"
        cortado = e["decision"].get("rechazo en la carga") == e["n"]
        alerta, listas, erp = ("—", "—", "—") if cortado else (
            e["alerta_confianza"], _conteo(e["estado_listas"], ESTADOS), _conteo(e["estado_erp"], ESTADOS))
        t.append(f"| {e['nombre']} | {e['confianza']} | {TIPOS[e['tipo']]} | {MEDIOS[e['medio']]} | {e['n']} | {alerta} | {listas} | "
                 f"{erp} | {pu} | {_conteo(e['decision'], DECISIONES)} | {_conteo(e['regla'])} |")
    con_error = [e for e in r["escenarios"] if e["id"] not in ("limpio", "lista")]
    solos = [e for e in con_error if e["decision"].get("aprobacion_automatica")]
    pa = proporcion_aprobadas(r["escenarios"])
    t += ["", "## Lectura", "",
          f"- Combinaciones de escenario con un error, tipo de persona y medio de pago (filas ejecutadas): {len(con_error)}, con "
          f"{pa['condiciones']} condiciones distintas. En {len(solos)} de ellas al menos un trámite con el error se aprueba solo:"]
    for e in solos:
        conf = "" if e["confianza"] == "—" else f"confianza {e['confianza']}; "
        t.append(f"  - {e['nombre']} ({conf}{TIPOS[e['tipo']]}, {MEDIOS[e['medio']]}): "
                 f"{e['decision']['aprobacion_automatica']} de {e['n']}.")
    replicas = (f"Cada combinación se aplicó a {pa['tramites_por_combinacion']} trámites sintéticos del mismo generador"
                if pa["tramites_por_combinacion"] else "Cada combinación se aplicó a varios trámites sintéticos del mismo generador")
    uniforme = ", que tomaron todos la misma decisión" if pa["decision_uniforme"] else ""
    t.append(f"- Proporción de combinaciones con un error que se aprueban solas: {pa['combinaciones_aprobadas']} de "
             f"{pa['combinaciones']} ({pa['porcentaje']} %). {replicas}{uniforme}, así que equivalen a {pa['tramites_aprobados']} "
             f"de {pa['tramites']} trámites, que no son observaciones independientes. Es una proporción de combinaciones de "
             "escenarios construidos, con aprobación simulada, no una tasa de falsas aprobaciones de la operación.")
    for x in pa["repetidas"]:
        conf = "" if x["confianza"] in (None, "—") else f"confianza {x['confianza']}; "
        t.append(f"- Condición repetida: la fila {x['id']} aplica la misma condición que {x['repite']} ({x['nombre']}; {conf}"
                 f"{TIPOS.get(x['tipo'], x['tipo'])}, {MEDIOS.get(x['medio'], x['medio'])}), con el mismo resultado; se cuenta "
                 "una vez.")
    t.append(f"- Proporción de condiciones distintas con un error que se aprueban solas: {pa['condiciones_aprobadas']} de "
             f"{pa['condiciones']} condiciones distintas ({pa['porcentaje_condiciones']} %), que equivalen a "
             f"{pa['tramites_aprobados_condiciones']} de {pa['tramites_condiciones']} trámites, que no son observaciones "
             "independientes. Es la proporción que informa la Tabla H4.")
    t.append("- Trámites con error que no se aprueban solos, por la regla que los detiene: " + _conteo(_detenidos(con_error)) + ".")
    t.append("- Los mismos trámites, por condición distinta: " + _conteo(pa["detenidos_condiciones"]) + ".")
    al_cierre = [e for e in con_error if e["puntaje"] and not e["decision"].get("rechazo en la carga")]
    sobre_umbral = [e for e in al_cierre if e["puntaje"]["mediana"] >= r["umbral"]]
    t.append(f"- De las {len(al_cierre)} combinaciones con error que llegan al cierre, en {len(sobre_umbral)} el puntaje (mediana) "
             f"alcanza el umbral de {r['umbral']} %: el puntaje no separa esos errores de los trámites limpios, y lo que los detiene, "
             "cuando se detienen, es la condición de los paquetes.")
    directos = Counter()
    for e in r["escenarios"]:
        directos.update(e["cierre_directo"])
    if directos:
        t.append("- Cuando el portal no deja continuar, el cierre invocado directamente, sin la interfaz, habría decidido: "
                 + _conteo(directos) + ".")
    t.append("")
    return "\n".join(t)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--salida", default=os.path.join(RAIZ, "resultados", "escenarios_alerta_aprobacion"))
    args = ap.parse_args(argv)
    if not _congelado():
        print(f"El código no coincide con la etiqueta {ETIQUETA}: no se corre nada.")
        return 2
    r = calcular()
    io.open(args.salida + ".json", "w", encoding="utf-8", newline="\n").write(json.dumps(r, ensure_ascii=False, indent=2))
    io.open(args.salida + ".md", "w", encoding="utf-8", newline="\n").write(informe_md(r))
    print(informe_md(r))
    return 0


if __name__ == "__main__":
    sys.exit(main())
