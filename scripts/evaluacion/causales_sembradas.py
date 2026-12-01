# -*- coding: utf-8 -*-
"""
Detección de las causales de rechazo con casos sintéticos sembrados (Tabla G10 de la tesis).

Cada caso es un trámite de persona jurídica en el flujo de gestión interna, con su RUT, su certificado de cámara y su
certificación bancaria generados por el generador sintético. A cada caso se le siembra una causal y se pasa por el flujo real del
prototipo congelado (`modulo1.cargar_rut`, `cargar_camara_comercio`, `seleccionar_medio_pago` y `cargar_certificacion_bancaria`,
con los extractores reales). Un caso cuenta como detectado si el flujo se detiene, es decir, si alguna de esas cargas no deja
pasar a la fase siguiente; se anota en qué documento se detuvo. Los trámites limpios son el control de falsas alarmas.

Causales sembradas:
  Documento vencido                         el RUT, la cámara o la certificación con más días que su límite a la fecha de carga
  Documento en blanco o de otro proveedor   un PDF en blanco en lugar del RUT o de la cámara, o una certificación bancaria de otro
                                            titular
  Archivo protegido con clave               uno de los tres documentos protegido con contraseña (seguridad estándar de PDF, RC4)
  Documento de otro tipo                    un documento cargado en la casilla de otro (certificación en lugar del RUT, RUT en
                                            lugar de la cámara, cámara en lugar de la certificación)
  NIT distinto entre documentos             un certificado de cámara de otro tercero
  Listado incompleto de representantes      no es un rechazo de carga: lo detectan los paquetes. Se toma de los casos sembrados del
                                            Apéndice K (docs/resultados_sembrados), un representante omitido por una de las fuentes

Ningún dato es real. El informe no trae ningún valor de documento. Lo que el flujo escribe (base del ERP simulado, repositorio
documental) va a una carpeta temporal: el repositorio del proyecto no se toca.

Uso:
    python scripts/evaluacion/causales_sembradas.py [--casos 25] [--semilla 11] [--salida resultados/causales_sembradas.md]
"""
import argparse
import hashlib
import io
import json
import os
import random
import sys
import tempfile
from datetime import datetime, timedelta

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.join(os.environ.get("IDP_CODIGO") or RAIZ, "src"))
import idp_terceros  # noqa: E402,F401  el prototipo queda fijado en la copia evaluada (IDP_CODIGO) aunque otro script agregue después su src/
sys.path.insert(0, os.path.join(RAIZ, "scripts"))

import generar_documentos_sinteticos as gen  # noqa: E402

CAUSALES = ["Documento vencido", "Documento en blanco o de otro proveedor", "Archivo protegido con clave",
            "Documento de otro tipo", "NIT distinto entre documentos"]
CONTROL = "Trámite limpio (control)"
LISTADO = "Listado incompleto de representantes"
DOCUMENTOS = ("RUT", "Certificado de cámara", "Certificación bancaria")
SEMBRADOS = os.path.join(RAIZ, "docs", "resultados_sembrados", "casos_sembrados_semilla11.json")
DEFECTOS_DE_LISTADO = ("P06", "P07")   # representante omitido por una de las dos fuentes (hay otros)

# ---------------------------------------------------------------------------------------------
# PDF protegido con contraseña (seguridad estándar de PDF, revisión 2, RC4 de 40 bits)
# ---------------------------------------------------------------------------------------------

_RELLENO = bytes.fromhex("28BF4E5E4E758A4164004E56FFFA01082E2E00B6D0683E802F0CA9FE6453697A")


def _rc4(clave, datos):
    s = list(range(256))
    j = 0
    for i in range(256):
        j = (j + s[i] + clave[i % len(clave)]) % 256
        s[i], s[j] = s[j], s[i]
    i = j = 0
    salida = bytearray()
    for byte in datos:
        i = (i + 1) % 256
        j = (j + s[i]) % 256
        s[i], s[j] = s[j], s[i]
        salida.append(byte ^ s[(s[i] + s[j]) % 256])
    return bytes(salida)


def _rellenar(clave):
    return (clave.encode("latin-1") + _RELLENO)[:32]


def escribir_pdf_protegido(paginas, ruta, clave_usuario, clave_propietario="propietario"):
    """El mismo PDF de texto plano del generador, cifrado con la seguridad estándar (V1, R2, 40 bits): sin la clave de usuario
    no se puede abrir."""
    ident = hashlib.md5(ruta.encode()).digest()
    permisos = -4                                         # todos los permisos; lo que impide abrirlo es la clave de usuario
    o_valor = _rc4(hashlib.md5(_rellenar(clave_propietario)).digest()[:5], _rellenar(clave_usuario))
    clave = hashlib.md5(_rellenar(clave_usuario) + o_valor + permisos.to_bytes(4, "little", signed=True) + ident).digest()[:5]
    u_valor = _rc4(clave, _RELLENO)

    def cifrar(numero, datos):
        return _rc4(hashlib.md5(clave + numero.to_bytes(3, "little") + (0).to_bytes(2, "little")).digest()[:10], datos)

    objetos = [b"", b""]
    objetos.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>")
    ids_paginas = []
    for lineas in paginas:
        lineas = list(lineas) + ["", gen.LEYENDA]
        partes = [b"BT", b"/F1 9.0 Tf", b"13.000 TL", b"40 810 Td"] + [b"(" + gen._escapar(l) + b") Tj T*" for l in lineas] + [b"ET"]
        flujo = cifrar(len(objetos) + 1, b"\n".join(partes))
        objetos.append(b"<< /Length " + str(len(flujo)).encode() + b" >>\nstream\n" + flujo + b"\nendstream")
        contenido = len(objetos)
        objetos.append(("<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 3 0 R >> >> "
                        "/Contents %d 0 R >>" % contenido).encode())
        ids_paginas.append(len(objetos))
    objetos[0] = b"<< /Type /Catalog /Pages 2 0 R >>"
    objetos[1] = ("<< /Type /Pages /Kids [%s] /Count %d >>" % (" ".join(f"{i} 0 R" for i in ids_paginas), len(ids_paginas))).encode()
    objetos.append(b"<< /Filter /Standard /V 1 /R 2 /O <" + o_valor.hex().encode() + b"> /U <" + u_valor.hex().encode()
                   + b"> /P " + str(permisos).encode() + b" >>")
    cifrado = len(objetos)
    salida = io.BytesIO()
    salida.write(b"%PDF-1.4\n")
    posiciones = []
    for n, cuerpo in enumerate(objetos, 1):
        posiciones.append(salida.tell())
        salida.write(f"{n} 0 obj\n".encode() + cuerpo + b"\nendobj\n")
    inicio = salida.tell()
    salida.write(f"xref\n0 {len(objetos) + 1}\n".encode() + b"0000000000 65535 f \n")
    for p in posiciones:
        salida.write(f"{p:010d} 00000 n \n".encode())
    salida.write(("trailer\n<< /Size %d /Root 1 0 R /Encrypt %d 0 R /ID [<%s> <%s>] >>\nstartxref\n%d\n%%%%EOF\n"
                  % (len(objetos) + 1, cifrado, ident.hex(), ident.hex(), inicio)).encode())
    with open(ruta, "wb") as f:
        f.write(salida.getvalue())


# ---------------------------------------------------------------------------------------------
# Casos
# ---------------------------------------------------------------------------------------------

def _paginas(t, hoy, rng):
    return {"RUT": gen.paginas_rut(t, hoy), "Certificado de cámara": gen.paginas_camara(t, hoy, rng),
            "Certificación bancaria": gen.paginas_certificacion(t, hoy)}


def _tercero(rng, indice, hoy):
    """Persona jurídica con documentos recientes (el RUT de ayer), para que la única causal sea la sembrada."""
    t = gen.crear_tercero(rng, indice, hoy, "juridica")
    t["fecha_rut"] = hoy - timedelta(days=1)
    t["fecha_cc"] = hoy - timedelta(days=1)
    t["fecha_cb"] = hoy - timedelta(days=1)
    return t


def casilla_del_defecto(causal, k):
    """Casilla en que _caso siembra la causal del caso k (la elige k % 3), o None si la causal no va en una casilla."""
    if causal in ("Documento vencido", "Documento en blanco o de otro proveedor", "Archivo protegido con clave",
                  "Documento de otro tipo"):
        return DOCUMENTOS[k % 3]
    if causal == "NIT distinto entre documentos":
        return "Certificado de cámara"
    return None


def _caso(causal, k, rng, hoy, carpeta):
    """Archivos de un caso (un PDF por casilla) y la fecha de carga."""
    t = _tercero(rng, 1000 + k, hoy)
    otro = _tercero(rng, 5000 + k, hoy)
    paginas = _paginas(t, hoy, rng)
    rutas = {}
    for doc in DOCUMENTOS:
        rutas[doc] = os.path.join(carpeta, f"c{k:04d}_{DOCUMENTOS.index(doc)}.pdf")
        gen.escribir_pdf(paginas[doc], rutas[doc])
    fecha_carga = hoy
    variante = k % 3
    if causal == "Documento vencido":
        if variante == 0:                                   # RUT de más de 90 días
            fecha_carga = hoy + timedelta(days=120)
        elif variante == 1:                                 # cámara de más de 30 días, RUT vigente
            t["fecha_rut"] = hoy + timedelta(days=34)
            fecha_carga = hoy + timedelta(days=35)
        else:                                               # certificación de más de 30 días, RUT y cámara vigentes
            t["fecha_rut"] = t["fecha_cc"] = hoy + timedelta(days=34)
            fecha_carga = hoy + timedelta(days=35)
        paginas = _paginas(t, hoy, rng)
        for doc in DOCUMENTOS:
            gen.escribir_pdf(paginas[doc], rutas[doc])
    elif causal == "Documento en blanco o de otro proveedor":
        if variante == 0:
            gen.escribir_pdf([[""]], rutas["RUT"])
        elif variante == 1:
            gen.escribir_pdf([[""]], rutas["Certificado de cámara"])
        else:
            gen.escribir_pdf(gen.paginas_certificacion(otro, hoy), rutas["Certificación bancaria"])
    elif causal == "Archivo protegido con clave":
        doc = DOCUMENTOS[variante]
        escribir_pdf_protegido(paginas[doc], rutas[doc], clave_usuario=f"clave{k}")
    elif causal == "Documento de otro tipo":
        if variante == 0:
            gen.escribir_pdf(paginas["Certificación bancaria"], rutas["RUT"])
        elif variante == 1:
            gen.escribir_pdf(paginas["RUT"], rutas["Certificado de cámara"])
        else:
            gen.escribir_pdf(paginas["Certificado de cámara"], rutas["Certificación bancaria"])
    elif causal == "NIT distinto entre documentos":
        gen.escribir_pdf(gen.paginas_camara(otro, hoy, rng), rutas["Certificado de cámara"])
    return t, rutas, fecha_carga


def _visible(respuesta):
    actualizacion = respuesta[1] if isinstance(respuesta, tuple) and len(respuesta) > 1 else {}
    return bool(actualizacion.get("visible")) if isinstance(actualizacion, dict) else True


def _correr_flujo(modulo1, t, rutas, fecha_carga):
    """Documento en que el flujo se detuvo, o None si el trámite pasó las tres cargas."""
    antes = set(modulo1.TRAMITES)
    mensaje, _ = modulo1.generar_invitacion(t["nit"], "juridica", t["razon_social"], "proveedor", "",
                                            flujo=modulo1.FLUJO_GESTION_INTERNA, solicitante="CAUSALES SEMBRADAS")
    nuevos = [c for c in modulo1.TRAMITES if c not in antes]
    if len(nuevos) != 1:
        raise RuntimeError("No se pudo crear el trámite del caso: " + str(mensaje)[:80])
    codigo = nuevos[0]
    modulo1.TRAMITES[codigo]["t_primer_documento"] = fecha_carga
    if not _visible(modulo1.cargar_rut(codigo, rutas["RUT"])):
        return "RUT"
    if not _visible(modulo1.cargar_camara_comercio(codigo, rutas["Certificado de cámara"])):
        return "Certificado de cámara"
    respuesta = modulo1.seleccionar_medio_pago(codigo, "transferencia")
    if not _visible(respuesta):
        return "Selección del medio de pago"
    if not _visible(modulo1.cargar_certificacion_bancaria(codigo, rutas["Certificación bancaria"])):
        return "Certificación bancaria"
    return None


def _listado_de_representantes():
    with open(SEMBRADOS, encoding="utf-8") as f:
        sembrados = json.load(f)
    casos = detectados = 0
    for codigo in DEFECTOS_DE_LISTADO:
        fila = sembrados["por_defecto"][codigo]
        casos += int(fila["casos"])
        detectados += int(fila["detectados"])
    return {"casos": casos, "detectados": detectados, "por_documento": {},
            "fuente": "docs/resultados_sembrados/casos_sembrados_semilla11.json (defectos P06 y P07, Apéndice K)"}


def version_del_codigo():
    """Etiqueta congelada con la que coincide el código (src/, cuaderno y config/), o None."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("verificar_congelamiento_cs", os.path.join(AQUI, "verificar_congelamiento.py"))
    vc = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(vc)
    for etiqueta in ("evaluacion-congelada-v2", "evaluacion-congelada"):
        if vc.verificar(etiqueta=etiqueta)[0]:
            return etiqueta
    return None


def ejecutar(casos_por_causal=25, semilla=11, hoy=None, carpeta=None):
    hoy = hoy or datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    carpeta = carpeta or tempfile.mkdtemp(prefix="causales_")
    from idp_terceros import modulo1, modulo5
    modulo5.RUTA_BASE_DATOS_ERP = os.path.join(carpeta, "erp_causales.db")
    modulo1.guardar_documento = lambda *a, **k: {"valido": False}       # no se archiva nada en el repositorio documental
    rng = random.Random(f"causales-{semilla}")
    por_causal = {}
    k = 0
    for causal in [CONTROL] + CAUSALES:
        detectados, por_documento, casos_por_documento = 0, {}, {}
        for _ in range(casos_por_causal):
            k += 1
            casilla = casilla_del_defecto(causal, k)
            if casilla:
                casos_por_documento[casilla] = casos_por_documento.get(casilla, 0) + 1
            t, rutas, fecha = _caso(causal, k, rng, hoy, carpeta)
            donde = _correr_flujo(modulo1, t, rutas, fecha)
            if donde:
                detectados += 1
                por_documento[donde] = por_documento.get(donde, 0) + 1
        por_causal[causal] = {"casos": casos_por_causal, "detectados": detectados, "por_documento": por_documento,
                              "casos_por_documento": casos_por_documento,
                              "fuente": "flujo del prototipo congelado con casos sintéticos sembrados"}
    por_causal[LISTADO] = _listado_de_representantes()
    return {"semilla": semilla, "fecha_de_generacion": f"{hoy:%Y-%m-%d}", "casos_por_causal": casos_por_causal,
            "version_del_codigo": version_del_codigo(), "por_causal": por_causal}


def informe_md(r):
    s = ["# Detección de las causales de rechazo con casos sintéticos sembrados (Tabla G10)", "",
         f"Semilla {r['semilla']}; {r['casos_por_causal']} casos por causal, cada uno un trámite de persona jurídica en el flujo de "
         "gestión interna, pasado por el flujo real del prototipo congelado. Un caso cuenta como detectado si alguna carga no deja "
         "pasar a la fase siguiente. Ningún dato es real.", "",
         f"Versión del código: etiqueta `{r.get('version_del_codigo') or 'ninguna (código sin congelar)'}`.", "",
         "| Causal | Casos sembrados | Casos por casilla | Detectados | Recall | Documento en que se detuvo |",
         "|---|---|---|---|---|---|"]
    for causal, v in r["por_causal"].items():
        recall = f"{100 * v['detectados'] / v['casos']:.0f} %" if v["casos"] else "—"
        donde = "; ".join(f"{d}: {n}" for d, n in sorted(v["por_documento"].items())) or ("Paquetes de salida" if causal == LISTADO else "—")
        casillas = "; ".join(f"{d}: {n}" for d, n in sorted(v.get("casos_por_documento", {}).items())) or "—"
        s.append(f"| {causal} | {v['casos']} | {casillas} | {v['detectados']} | {recall} | {donde} |")
    s += ["", "## Notas", "",
          f"- El control son trámites limpios: un caso detectado ahí es una falsa alarma.",
          f"- «{LISTADO}» no se detecta al cargar: lo detectan los paquetes de salida al cruzar las fuentes. Su fila viene de "
          f"{r['por_causal'][LISTADO]['fuente']}.",
          "- La frecuencia de cada causal en la operación necesita el registro de rechazos de la organización, que no se recibió.",
          "- El archivo protegido con clave usa la seguridad estándar de PDF (RC4 de 40 bits): es la que el prototipo distingue de un "
          "archivo dañado."]
    return "\n".join(s) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--casos", type=int, default=25)
    ap.add_argument("--semilla", type=int, default=11)
    ap.add_argument("--hoy", default=None, help="AAAA-MM-DD; por defecto, hoy")
    ap.add_argument("--salida", default=os.path.join(RAIZ, "resultados", "causales_sembradas.md"))
    args = ap.parse_args(argv)
    hoy = datetime.strptime(args.hoy, "%Y-%m-%d") if args.hoy else None
    with tempfile.TemporaryDirectory(prefix="causales_") as carpeta:
        r = ejecutar(args.casos, args.semilla, hoy, carpeta)
    os.makedirs(os.path.dirname(os.path.abspath(args.salida)), exist_ok=True)
    io.open(args.salida, "w", encoding="utf-8", newline="\n").write(informe_md(r))
    with io.open(os.path.splitext(args.salida)[0] + ".json", "w", encoding="utf-8", newline="\n") as f:
        json.dump(r, f, ensure_ascii=False, indent=1)
    print(f"Informe escrito en {args.salida}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
