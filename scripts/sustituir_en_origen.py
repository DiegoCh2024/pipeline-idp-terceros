# -*- coding: utf-8 -*-
"""
Sustituye en origen los datos de un documento real, EN EL EQUIPO DE QUIEN LO TIENE, para poder usarlo después en un
servicio en línea (por ejemplo Google Colab) sin que los valores reales salgan del equipo.

Para cada participante recibe sus PDF con texto (RUT, certificado de la cámara de comercio y certificación bancaria),
lee los campos con los extractores del proyecto y reemplaza los valores que identifican a personas o empresas por
valores sintéticos del mismo formato:
  - NIT: se cambia por otro con dígito de verificación válido, el mismo en los tres documentos;
  - cédulas, cuentas, teléfonos, matrícula y número de formulario: dígitos distintos de la misma longitud, con sus
    mismos puntos y espacios;
  - nombres y razones sociales: palabra por palabra, con las mismas mayúsculas, el mismo valor en todos los documentos;
  - correos: `participanteN@ejemplo.test`; dirección y código de verificación: valores genéricos.
Se conservan las fechas, los códigos de actividad económica y de responsabilidad y las etiquetas del formulario.

El PDF que sale es un PDF nuevo: solo texto, una línea por línea del original, sin imágenes, sin códigos QR ni de barras
y sin metadatos. No sirve para PDF escaneados ni fotografías (no tienen texto); esos se enmascaran a mano.

Al terminar, comprueba con el verificador de anonimización que ningún valor original quedó en las salidas y, con
--comprobar-lectura, que los extractores leen lo mismo en el documento sustituido que en el original (comparando por
nombre de campo, sin imprimir valores).

NUNCA imprime los valores originales ni los sintéticos. La tabla de equivalencias vive solo en memoria; con
--mapa-salida se guarda en un archivo que contiene datos reales: debe quedar fuera del repositorio y borrarse al terminar.

Uso (un participante por ejecución, para que los tres documentos compartan los mismos reemplazos):
    python scripts/sustituir_en_origen.py P01 rut.pdf camara.pdf banco.pdf --salida sustituidos --comprobar-lectura
"""
import argparse
import json
import os
import random
import re
import subprocess
import sys
import unicodedata

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
sys.path.insert(0, os.path.join(RAIZ, "src"))
sys.path.insert(0, AQUI)

import verificar_anonimizacion as ver  # noqa: E402
from casos_sembrados import APELLIDOS, NOMBRES  # noqa: E402
from estructura_sin_datos import vocabulario  # noqa: E402
from generar_documentos_sinteticos import escribir_pdf  # noqa: E402
from idp_terceros.rut import calcular_dv_nit  # noqa: E402

LEYENDA = "Documento con datos sustituidos para prueba, sin valor legal."
PALABRAS_QUE_NO_SE_CAMBIAN = {"del", "las", "los", "sas", "ltda", "sa", "cia", "cía", "para", "con", "por", "sus",
                              "que", "una", "uno", "S.A.S"}
SEPARADORES = r"[^A-Za-z0-9]{0,3}"
# Palabras de los documentos que no son datos de nadie (meses, cargos, ciudades y bancos conocidos, texto legal corriente):
# solo sirven para que el aviso de «palabras que no son etiquetas» no sea ruido.
PALABRAS_CONOCIDAS = {
    "ejemplo", "participante", "calle", "documento", "sustituidos", "prueba", "valor", "legal", "colombia", "datos",
    "test", "enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
    "noviembre", "diciembre", "gerente", "presidente", "suplente", "representante", "representantes", "legales",
    "constar", "hacemos", "nuestro", "cliente", "tiene", "esta", "este", "encuentra", "indefinida", "vigente", "reforma",
    "registrada", "inscripcion", "decreto", "ciiu", "ninguna", "bogota", "medellin", "cali", "antioquia", "cundinamarca",
    "bancolombia", "davivienda", "bbva", "sintetico", "sintetica",
}


def _sin_tildes(texto):
    t = unicodedata.normalize("NFKD", texto or "")
    return "".join(c for c in t if not unicodedata.combining(c))


def _clase_letra(c):
    equivalentes = {"a": "aáàäâ", "e": "eéèëê", "i": "iíìïî", "o": "oóòöô", "u": "uúùüû", "n": "nñ"}
    base = _sin_tildes(c).lower()
    return "[" + re.escape(equivalentes[base]) + "]" if base in equivalentes else re.escape(c)


class Sustituidor:
    """Tabla de equivalencias en memoria y aplicación sobre líneas de texto."""

    def __init__(self, semilla=7):
        self.rng = random.Random(semilla)
        self.vocabulario = vocabulario()
        self.digitos = {}      # dígitos originales -> dígitos sintéticos
        self.tokens = {}       # palabra original (sin tildes, minúscula) -> palabra sintética (minúscula)
        self.correos = {}
        self.textos = {}       # texto exacto -> reemplazo (direcciones)
        self.codigos = {}      # alfanuméricos -> sintético
        self.originales_nombres = []   # nombres completos, para el verificador
        self._usadas = set()
        self._regex = None

    # ---------------------------------------------------------------- registro de valores
    def _digitos_nuevos(self, n, conservar_primero=None):
        while True:
            primero = conservar_primero if conservar_primero else str(self.rng.randint(1, 9))
            d = primero + "".join(str(self.rng.randint(0, 9)) for _ in range(n - 1))
            if d not in self._usadas:
                self._usadas.add(d)
                return d

    def registrar_numero(self, valor, nit_con_dv=None, conservar_primero=False):
        """`nit_con_dv`: True/False si se sabe que el valor trae el dígito de verificación pegado; None = detectarlo."""
        d = re.sub(r"\D", "", str(valor or ""))
        if len(d) < 6 or d in self.digitos:
            return
        con_dv = nit_con_dv
        if con_dv is None:
            con_dv = len(d) >= 8 and str(calcular_dv_nit(d[:-1])) == d[-1]
        if con_dv:
            base, dv = d[:-1], d[-1]
            sintetico_base = self.digitos.get(base) or self._digitos_nuevos(len(base))
            self.digitos.setdefault(base, sintetico_base)
            self.digitos[d] = sintetico_base + str(calcular_dv_nit(sintetico_base))
        else:
            self.digitos[d] = self._digitos_nuevos(len(d), d[0] if conservar_primero and d[0] == "3" else None)

    def registrar_nit(self, base, dv=None):
        b = re.sub(r"\D", "", str(base or ""))
        if len(b) < 6:
            return
        if b not in self.digitos:
            self.digitos[b] = self._digitos_nuevos(len(b))
        if dv not in (None, ""):
            self.digitos.setdefault(b + str(dv), self.digitos[b] + str(calcular_dv_nit(self.digitos[b])))

    def registrar_nombre(self, texto):
        texto = (texto or "").strip()
        if not texto:
            return
        self.originales_nombres.append(texto)
        for palabra in re.findall(r"[^\W\d_]{3,}", texto):
            clave = _sin_tildes(palabra).lower()
            if clave in self.tokens or clave in self.vocabulario or clave in PALABRAS_QUE_NO_SE_CAMBIAN:
                continue
            candidatos = [x.lower() for x in (NOMBRES + APELLIDOS)]
            self.rng.shuffle(candidatos)
            for c in candidatos:
                c = _sin_tildes(c).lower()
                if c != clave and c not in self._usadas and c not in self.vocabulario:
                    self._usadas.add(c)
                    self.tokens[clave] = c
                    break
            else:
                self.tokens[clave] = "xq" + str(len(self.tokens))

    def registrar_correo(self, texto):
        texto = (texto or "").strip().lower()
        if "@" in texto and texto not in self.correos:
            self.correos[texto] = f"participante{len(self.correos) + 1}@ejemplo.test"

    def registrar_direccion(self, texto):
        texto = " ".join((texto or "").split())
        if len(texto) >= 5 and texto not in self.textos:
            self.textos[texto] = f"CALLE {self.rng.randint(1, 99)} # {self.rng.randint(1, 99)}-{self.rng.randint(1, 99)}"

    def registrar_codigo(self, texto):
        texto = (texto or "").strip()
        if len(texto) >= 6 and texto not in self.codigos:
            alfabeto = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
            self.codigos[texto] = "".join(self.rng.choice(alfabeto) for _ in texto)

    # ---------------------------------------------------------------- aplicación
    def _compilar(self):
        partes = []
        for i, d in enumerate(sorted(self.digitos, key=len, reverse=True)):
            partes.append(f"(?P<d{i}>(?<!\\d)" + SEPARADORES.join(re.escape(c) for c in d) + "(?!\\d))")
        self._regex_numeros = re.compile("|".join(partes)) if partes else None
        self._lista_digitos = sorted(self.digitos, key=len, reverse=True)
        partes = []
        for i, t in enumerate(sorted(self.tokens, key=len, reverse=True)):
            partes.append(f"(?P<t{i}>(?<![^\\W\\d_])" + "".join(_clase_letra(c) for c in t) + "(?![^\\W\\d_]))")
        self._regex_tokens = re.compile("|".join(partes), re.IGNORECASE) if partes else None
        self._lista_tokens = sorted(self.tokens, key=len, reverse=True)
        self._regex = True

    def aplicar(self, linea):
        """Devuelve (línea sustituida, {categoría: cantidad})."""
        if self._regex is None:
            self._compilar()
        conteo = {"numeros": 0, "nombres": 0, "correos": 0, "direcciones": 0, "codigos": 0}

        def f_num(m):
            conteo["numeros"] += 1
            sintetico = iter(self.digitos[self._lista_digitos[int(m.lastgroup[1:])]])
            return "".join(next(sintetico) if c.isdigit() else c for c in m.group(0))

        def f_tok(m):
            conteo["nombres"] += 1
            nuevo = self.tokens[self._lista_tokens[int(m.lastgroup[1:])]]
            original = m.group(0)
            return nuevo.upper() if original.isupper() else (nuevo.capitalize() if original[0].isupper() else nuevo)

        for correo, nuevo in self.correos.items():
            linea, n = re.subn(re.escape(correo), nuevo, linea, flags=re.IGNORECASE)
            conteo["correos"] += n
        for texto, nuevo in self.textos.items():
            patron = r"\s+".join(re.escape(p) for p in texto.split())
            linea, n = re.subn(patron, nuevo, linea, flags=re.IGNORECASE)
            conteo["direcciones"] += n
        for codigo, nuevo in self.codigos.items():
            linea, n = re.subn(r"(?<![A-Za-z0-9])" + re.escape(codigo) + r"(?![A-Za-z0-9])", nuevo, linea)
            conteo["codigos"] += n
        if self._regex_numeros:
            linea = self._regex_numeros.sub(f_num, linea)
        if self._regex_tokens:
            linea = self._regex_tokens.sub(f_tok, linea)
        return linea, conteo

    def valor_esperado(self, valor):
        """El valor tal como debería leerse después de la sustitución (para --comprobar-lectura)."""
        return self.aplicar(str(valor))[0]

    # ---------------------------------------------------------------- para el verificador
    def entradas_verificador(self):
        entradas, n = [], 0
        for d in self.digitos:
            n += 1
            entradas.append({"indice": n, "tipo": "numero", "numeros": [d], "texto": None, "tokens": [], "correo": None})
        for correo in self.correos:
            n += 1
            entradas.append({"indice": n, "tipo": "correo", "numeros": [], "texto": None, "tokens": [], "correo": correo})
        for nombre in self.originales_nombres:
            n += 1
            texto = ver.normalizar(nombre)
            tokens = [t for t in re.findall(r"[A-ZÑ]{3,}", texto) if t not in ver.PALABRAS_VACIAS]
            entradas.append({"indice": n, "tipo": "texto", "numeros": [], "texto": texto, "tokens": tokens, "correo": None})
        for direccion in self.textos:
            n += 1
            entradas.append({"indice": n, "tipo": "texto", "numeros": [], "texto": ver.normalizar(direccion), "tokens": [],
                             "correo": None})
        return entradas


# =====================================================================
# Lectura de campos con los extractores del proyecto
# =====================================================================
def _clasificar(texto_pagina_1):
    t = _sin_tildes(texto_pagina_1).lower()
    if "tributari" in t and "identificaci" in t:
        return "RUT"
    if "existencia y representacion" in t or "camara de comercio" in t or "superintendencia" in t:
        return "CAMARA"
    return "BANCO"


def leer_paginas(ruta):
    import pdfplumber
    with pdfplumber.open(ruta) as pdf:
        paginas = [(p.extract_text() or "") for p in pdf.pages]
    if not paginas or not any(len(p.strip()) >= 20 for p in paginas):
        raise ValueError("el PDF no tiene capa de texto (es un escaneo o una fotografía): enmascárelo a mano")
    return paginas


def extraer(ruta, tipo):
    from idp_terceros.camara_comercio import extraer_camara_comercio
    from idp_terceros.certificacion_bancaria import extraer_certificacion_bancaria
    from idp_terceros.rut import POLITICA_VIGENCIA_REVISION_OBLIGATORIA, extraer_rut
    if tipo == "RUT":
        return extraer_rut(ruta, politica_vigencia=POLITICA_VIGENCIA_REVISION_OBLIGATORIA)
    if tipo == "CAMARA":
        return extraer_camara_comercio(ruta, politica_vigencia=POLITICA_VIGENCIA_REVISION_OBLIGATORIA)
    return extraer_certificacion_bancaria(ruta)


def registrar_valores(sust, resultado, tipo):
    """Registra en la tabla los valores que identifican a alguien, según lo que extrajo el prototipo."""
    campos = resultado.get("campos", {}) or {}

    def v(nombre):
        return (campos.get(nombre) or {}).get("valor")

    if tipo in ("RUT", "CAMARA"):
        sust.registrar_nit(v("nit"), v("dv"))
        for nombre in ("razon_social", "nombre_completo", "nombre_matriz_o_controlante", "sociedad_matriz"):
            sust.registrar_nombre(v(nombre))
        sust.registrar_direccion(v("direccion_principal"))
        sust.registrar_correo(v("correo_electronico"))
        for t in ("telefono_1", "telefono_2"):
            sust.registrar_numero(v(t), nit_con_dv=False, conservar_primero=True)
        sust.registrar_numero(v("numero_formulario"), nit_con_dv=False)
        sust.registrar_numero(v("matricula_no"), nit_con_dv=False)
        sust.registrar_codigo(v("codigo_verificacion"))
        for rep in resultado.get("representantes", []) or []:
            sust.registrar_numero(rep.get("numero_identificacion"), nit_con_dv=False)
            sust.registrar_nombre(rep.get("nombre_completo") or rep.get("nombre"))
        for socio in resultado.get("socios", []) or []:
            sust.registrar_numero(socio.get("identificacion_raw"))
            sust.registrar_nombre(socio.get("razon_social_o_nombre"))
        for rev in resultado.get("revisores_fiscales", []) or []:
            sust.registrar_nombre(rev.get("nombre"))
            sust.registrar_numero(rev.get("numero_identificacion"), nit_con_dv=False)
    else:
        sust.registrar_nombre(v("nombre_titular"))
        sust.registrar_numero(v("numero_identificacion_titular"))
        sust.registrar_numero(v("numero_cuenta"), nit_con_dv=False)


def registrar_lista_extra(sust, ruta, como_nit_si_el_dv_cuadra=False):
    """Valores adicionales que el extractor no captó, uno por línea (mismo formato que la lista del verificador).

    Con `como_nit_si_el_dv_cuadra` (modo sin extractores) un número de 10 dígitos cuyo último dígito es el DV del resto se
    registra como NIT, para que el nuevo conserve un DV válido y sea el mismo en todos los documentos."""
    for e in ver.cargar_identificadores(ruta):
        if e["tipo"] == "numero":
            for d in e["numeros"][:1]:
                if como_nit_si_el_dv_cuadra and len(d) in (9, 10):
                    from idp_terceros.rut import calcular_dv_nit
                    if len(d) == 10 and str(calcular_dv_nit(d[:-1])) == d[-1]:
                        sust.registrar_nit(d[:-1], d[-1])
                        continue
                sust.registrar_numero(d)
        elif e["tipo"] == "correo":
            sust.registrar_correo(e["correo"])
        elif e["tipo"] == "texto":
            sust.registrar_nombre(e["texto"].title())


# =====================================================================
# Sustitución y comprobaciones
# =====================================================================
def sustituir_paginas(sust, paginas):
    salida, total = [], {"numeros": 0, "nombres": 0, "correos": 0, "direcciones": 0, "codigos": 0}
    for texto in paginas:
        lineas = []
        for linea in texto.split("\n"):
            nueva, c = sust.aplicar(linea)
            lineas.append(nueva)
            for k in total:
                total[k] += c[k]
        salida.append(lineas)
    return salida, total


def secuencias_largas_restantes(paginas_sustituidas, sinteticos=()):
    """Posiciones (página, línea) con 8 o más dígitos que no son fechas ni valores ya sustituidos: para revisar a mano.
    No imprime valores."""
    hallazgos = []
    fecha = r"(19|20|99)\d{2}(0[1-9]|1[0-2])(0[1-9]|[12]\d|3[01])"
    ruido = (r"(?<![\d.])\d{1,3}\.(?=\s)",                   # números de casilla («87.»)
             r"\d{1,2}:\d{2}(?::\d{2})?",                  # horas
             r"\d{1,2}[/-]\d{1,2}[/-]\d{4}",              # fechas con separadores
             r"\$\s*[\d.,]+")                              # montos: solo si van después de un signo $
    for p, lineas in enumerate(paginas_sustituidas, 1):
        for l, linea in enumerate(lineas, 1):
            for patron in ruido:
                linea = re.sub(patron, " ", linea)
            for m in re.finditer(r"(?<!\d)(?:\d[^A-Za-z0-9]{0,3}){8,}(?!\d)", linea):
                d = re.sub(r"\D", "", m.group(0))
                if (re.fullmatch(fecha + "(" + fecha + ")?", d) or re.fullmatch(r"\d{2,4}" + fecha, d)):
                    continue  # fecha (aaaammdd), o un código de 2 a 4 dígitos seguido de una fecha
                if any(x in d or d in x for x in sinteticos):
                    continue  # es un valor sintético que acabamos de escribir
                hallazgos.append((p, l))
    return hallazgos


def lineas_con_palabras_desconocidas(paginas_sustituidas, sust, maximo=40):
    """Posiciones (página, línea) con palabras de 4 o más letras que no son etiquetas del formulario ni valores que ya se
    sustituyeron. Sirven para revisar a mano lo que los extractores no leen (por ejemplo, la hoja del contador o los
    establecimientos del RUT). No devuelve las palabras."""
    conocidas = set(sust.vocabulario) | set(sust.tokens.values()) | PALABRAS_CONOCIDAS
    posiciones = []
    for p, lineas in enumerate(paginas_sustituidas, 1):
        for l, linea in enumerate(lineas, 1):
            for palabra in re.findall(r"[^\W\d_]{4,}", linea):
                if _sin_tildes(palabra).lower() not in conocidas:
                    posiciones.append((p, l))
                    break
    return posiciones[:maximo], len(posiciones)


def comprobar_lectura(sust, originales, sustituidos):
    """Compara, por nombre de campo, lo que leen los extractores en el original y en el sustituido. Devuelve
    {documento: (campos comparados, [nombres de campo que no coinciden])}. No devuelve valores."""
    resultado = {}
    for (nombre, tipo), (orig, sust_res) in zip(originales.keys(), zip(originales.values(), sustituidos.values())):
        co, cs = orig.get("campos", {}) or {}, sust_res.get("campos", {}) or {}
        comparados, distintos = 0, []
        for campo, info in co.items():
            va, vb = (info or {}).get("valor"), (cs.get(campo) or {}).get("valor")
            if va in (None, ""):
                continue
            comparados += 1
            if campo == "dv":  # el dígito cambia con el NIT nuevo: debe ser el que corresponde a ese NIT
                nit_nuevo = re.sub(r"\D", "", str((cs.get("nit") or {}).get("valor") or ""))
                if not nit_nuevo or str(calcular_dv_nit(nit_nuevo)) != str(vb):
                    distintos.append(campo)
                continue
            esperado = sust.valor_esperado(va)
            norm = lambda x: re.sub(r"\s+", " ", str(x or "")).strip().rstrip(".")
            if norm(esperado) != norm(vb) and re.sub(r"\D", "", str(esperado)) != re.sub(r"\D", "", str(vb or "")):
                distintos.append(campo)
        for clave in ("representantes", "socios"):
            if len(orig.get(clave, []) or []) != len(sust_res.get(clave, []) or []):
                distintos.append(clave + " (cantidad)")
        if orig.get("estado") != sust_res.get("estado"):
            distintos.append("estado")
        resultado[nombre] = (comparados, distintos)
    return resultado


def _lista_fuera_del_repositorio(ruta):
    ruta = os.path.abspath(ruta)
    if not ruta.startswith(os.path.abspath(RAIZ) + os.sep):
        return True
    try:
        return subprocess.run(["git", "-C", RAIZ, "check-ignore", "-q", ruta], capture_output=True).returncode == 0
    except Exception:
        return False


def sustituir(codigo, archivos, carpeta_salida, extra=None, semilla=7, comprobar=False, mapa_salida=None, imprimir=print,
              usar_extractores=True):
    """Devuelve 0 si todo salió bien, 1 si algún valor original quedó en las salidas o una lectura cambió.

    Con usar_extractores=False el prototipo NO lee los originales: se sustituye solo lo que trae la lista `extra`, escrita por la
    persona. Es el modo para los documentos del conjunto reservado, que no deben pasar por el prototipo antes de la evaluación
    (si se usan los extractores, la sustitución se hace después de crear la etiqueta evaluacion-congelada y sin corregir nada)."""
    if not usar_extractores and (comprobar or not extra):
        raise ValueError("sin extractores hace falta la lista de valores (--extra) y no se puede comprobar la lectura")
    os.makedirs(carpeta_salida, exist_ok=True)
    sust = Sustituidor(semilla)
    leidos = {}
    for ruta in archivos:
        paginas = leer_paginas(ruta)
        tipo = _clasificar(paginas[0])
        leidos[ruta] = (paginas, tipo, extraer(ruta, tipo) if usar_extractores else {})
    for ruta, (paginas, tipo, resultado) in leidos.items():
        registrar_valores(sust, resultado, tipo)
    if extra:
        registrar_lista_extra(sust, extra, como_nit_si_el_dv_cuadra=not usar_extractores)
    imprimir(f"Participante {codigo}: {len(archivos)} documento(s); la tabla de equivalencias tiene "
             f"{len(sust.digitos)} número(s), {len(sust.tokens)} palabra(s) de nombre, {len(sust.correos)} correo(s) y "
             f"{len(sust.textos)} dirección(es); sus valores no se imprimen.")
    salidas, estado = {}, 0
    entradas = sust.entradas_verificador()
    usados = {}
    for ruta, (paginas, tipo, resultado) in leidos.items():
        usados[tipo] = usados.get(tipo, 0) + 1
        sufijo = "" if usados[tipo] == 1 else str(usados[tipo])
        destino = os.path.join(carpeta_salida, f"{codigo}_{tipo}{sufijo}.pdf")
        sustituidas, total = sustituir_paginas(sust, paginas)
        escribir_pdf(sustituidas, destino, titulo=f"Documento de {codigo}", leyenda=LEYENDA, autoajuste=True)
        salidas[destino] = (tipo, sustituidas)
        restantes = secuencias_largas_restantes(sustituidas, set(sust.digitos.values()))
        imprimir(f"  {os.path.basename(destino)} [{tipo}, {len(paginas)} pág.]: sustituidos "
                 f"{total['numeros']} número(s), {total['nombres']} palabra(s) de nombre, {total['correos']} correo(s), "
                 f"{total['direcciones']} dirección(es), {total['codigos']} código(s)")
        if restantes:
            imprimir(f"    REVISAR A MANO: {len(restantes)} secuencia(s) de 8 o más dígitos que no se sustituyeron (página, "
                     f"línea): " + ", ".join(f"{p}-{l}" for p, l in restantes[:12]))
        posiciones, total_lineas = lineas_con_palabras_desconocidas(sustituidas, sust)
        if total_lineas:
            imprimir(f"    REVISAR A MANO: {total_lineas} línea(s) con palabras que no son etiquetas ni valores sustituidos "
                     "(pueden ser datos que los extractores no leen: contador, establecimientos). Abra el PDF de salida y "
                     "revise, en (página-línea): " + ", ".join(f"{p}-{l}" for p, l in posiciones))
    # Comprobación con el verificador, sobre el texto de las salidas
    hallazgos = 0
    for destino, (tipo, paginas) in salidas.items():
        r = ver.revisar_archivo(destino, entradas)
        hallazgos += len(r["hallazgos"])
    imprimir("Verificación de anonimización: " + ("SIN valores originales en las salidas." if not hallazgos else
             f"{hallazgos} HALLAZGO(S): no use estos archivos; revise la lista de valores y vuelva a ejecutar."))
    if hallazgos:
        estado = 1
    if comprobar:
        sustituidos = {d: extraer(d, t) for d, (t, _) in salidas.items()}
        originales = {(os.path.basename(d), t): leidos[o][2] for (d, (t, _)), o in zip(salidas.items(), leidos)}
        res = comprobar_lectura(sust, {k: v for k, v in originales.items()}, {os.path.basename(d): v for d, v in sustituidos.items()})
        for nombre, (comparados, distintos) in res.items():
            if distintos:
                estado = max(estado, 0)
                imprimir(f"  Lectura de {nombre}: {comparados} campos comparados; DIFIEREN: {', '.join(sorted(set(distintos)))}")
            else:
                imprimir(f"  Lectura de {nombre}: {comparados} campos comparados; los extractores leen lo mismo.")
    if mapa_salida:
        if not _lista_fuera_del_repositorio(mapa_salida):
            imprimir("ERROR: el archivo de equivalencias contiene datos reales y no puede quedar dentro del repositorio.")
            return 3
        with open(mapa_salida, "w", encoding="utf-8") as f:
            json.dump({"numeros": sust.digitos, "palabras": sust.tokens, "correos": sust.correos, "direcciones": sust.textos,
                       "codigos": sust.codigos}, f, ensure_ascii=False, indent=1)
        imprimir(f"AVISO: el archivo de equivalencias tiene datos reales. Guárdelo fuera del repositorio y bórrelo al terminar.")
    imprimir("Recuerde: los PDF originales se borran al terminar la sesión; a Colab solo suben los de la carpeta de salida.")
    return estado


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("codigo", help="código del participante, por ejemplo P01")
    ap.add_argument("pdf", nargs="+", help="PDF originales del participante (con texto)")
    ap.add_argument("--salida", default="sustituidos")
    ap.add_argument("--extra", default=None, help="lista de valores adicionales que el extractor no captó (uno por línea)")
    ap.add_argument("--semilla", type=int, default=7)
    ap.add_argument("--comprobar-lectura", action="store_true")
    ap.add_argument("--sin-extractores", action="store_true",
                    help="no pasar los originales por el prototipo: se sustituye solo lo que trae --extra (conjunto reservado)")
    ap.add_argument("--mapa-salida", default=None)
    args = ap.parse_args(argv)
    for p in args.pdf:
        if not os.path.isfile(p):
            print("ERROR: no se encontró alguno de los PDF indicados.")
            return 3
    if not re.fullmatch(r"[A-Za-z]\d{2,3}", args.codigo):
        print("ERROR: el código del participante debe ser una letra y dos o tres dígitos (P01), sin datos personales.")
        return 3
    try:
        return sustituir(args.codigo, args.pdf, args.salida, args.extra, args.semilla, args.comprobar_lectura, args.mapa_salida,
                         usar_extractores=not args.sin_extractores)
    except ValueError as e:
        print(f"ERROR: {e}.")
        return 3


if __name__ == "__main__":
    sys.exit(main())
