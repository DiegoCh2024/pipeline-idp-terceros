# -*- coding: utf-8 -*-
"""
Regenera los módulos importables de src/idp_terceros a partir de las celdas de
código del notebook Pipeline_IDP_Terceros.ipynb.

El notebook sigue siendo la fuente de verdad (así se puede seguir editando y
corriendo directamente en Colab); este script solo "exporta" las mismas
celdas a archivos .py planos para que scripts/tests puedan importarlas sin
depender de Jupyter. Ejecutar después de cualquier cambio en el notebook:

    python scripts/build_src_from_notebook.py

Cada celda se referencia por (índice, marcador) en vez de solo el índice: el
marcador es una subcadena que debe aparecer al inicio de esa celda. Si una
edición del notebook inserta o mueve celdas y los índices quedan
desactualizados, el script falla con un error claro señalando cuál celda no
coincide, en vez de generar silenciosamente el archivo equivocado (esto ya
pasó una vez al mover celdas para la sección de revisión manual).
"""
import io
import json
import os

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NB_PATH = os.path.join(RAIZ, "Pipeline_IDP_Terceros.ipynb")
SRC_DIR = os.path.join(RAIZ, "src", "idp_terceros")

CABECERA = (
    "# -*- coding: utf-8 -*-\n"
    "# ARCHIVO GENERADO — no editar a mano.\n"
    "# Fuente: Pipeline_IDP_Terceros.ipynb (celdas {celdas})\n"
    "# Regenerar con: python scripts/build_src_from_notebook.py\n\n"
)

MODULOS = {
    "parametros.py": {
        "celdas": [
            (4, "# PARÁMETROS DEL PROYECTO"),
        ],
        "imports_extra": "",
    },
    "entorno.py": {
        "celdas": [
            (3, "# REGISTRO DEL ENTORNO"),
        ],
        "imports_extra": "",
    },
    "rut.py": {
        "celdas": [
            (6, "import re"),
            (8, "# CATÁLOGOS DE REFERENCIA"),
            (10, "# UTILIDADES GENERALES"),
            (12, "# HOJA 1"),
            (14, "# HOJA 2"),
            (16, "# HOJA 3"),
            (18, "# HOJA 4"),
            (20, '# ESCENARIO "PDF ESCANEADO"'),
            (22, "# ORQUESTADOR"),
        ],
        "imports_extra": "from .parametros import PARAMETROS\n\n",
    },
    "camara_comercio.py": {
        "celdas": [
            (31, "VIGENCIA_MAXIMA_DIAS_CC"),
            (33, "def parsear_camara_comercio"),
            (35, "# Cargos conocidos"),
            (37, "# ORQUESTADOR"),
            (39, "def cruzar_rut_camara_comercio"),
        ],
        "imports_extra": (
            "from .parametros import PARAMETROS\n"
            "import re\n"
            "from datetime import datetime, timedelta\n"
            "from .rut import (\n"
            "    detectar_pais_extranjero, aplicar_politica_vigencia, POLITICA_VIGENCIA_RECHAZAR, _solo_digitos,\n"
            ")\n\n"
        ),
    },
    "certificacion_bancaria.py": {
        "celdas": [
            (48, "VIGENCIA_MAXIMA_DIAS_CB"),
            (50, "# Frases conectoras"),
            (52, 'def parsear_certificacion_bancaria'),
            (54, "# ORQUESTADOR"),
        ],
        "imports_extra": (
            "from .parametros import PARAMETROS\n"
            "import re\n"
            "from datetime import datetime, timedelta\n"
            "from .rut import detectar_pais_extranjero\n"
            "from .camara_comercio import _MESES\n\n"
        ),
    },
    "modulo1.py": {
        "celdas": [
            (60, '# "ERP simulado"'),
            (62, "# PORTAL DEL PROVEEDOR"),
            (64, "def construir_payload_tercero"),
        ],
        "imports_extra": (
            "from .parametros import PARAMETROS\n"
            "import re\n"
            "import gradio as gr\n"
            "from datetime import datetime, timedelta\n"
            "from .rut import extraer_rut, POLITICA_VIGENCIA_RECHAZAR, POLITICA_VIGENCIA_REVISION_OBLIGATORIA\n"
            "from .camara_comercio import extraer_camara_comercio, cruzar_rut_camara_comercio\n"
            "from .certificacion_bancaria import extraer_certificacion_bancaria\n"
            "from .modulo5 import siguiente_codigo_tramite\n"
            "from .modulo6 import guardar_documento, RUTA_BASE_REPOSITORIO\n\n"
        ),
    },
    "modulo3.py": {
        "celdas": [
            (69, "# MÓDULO 3 — UTILIDADES DE COMPARACIÓN DIFUSA"),
            (71, "# MÓDULO 3 — CONSOLIDACIÓN DE REPRESENTANTES Y SOCIOS"),
            (73, "# MÓDULO 3 — ORQUESTADOR"),
        ],
        "imports_extra": "import re\nfrom rapidfuzz import fuzz\nfrom .parametros import PARAMETROS\n\n",
    },
    "modulo4.py": {
        "celdas": [
            (79, "# MÓDULO 4 — SCORE DE CONFIABILIDAD DE LA EXTRACCIÓN"),
            (81, "# MÓDULO 4 — COMPLIANCE SIMULADO"),
            (83, "# MÓDULO 4 — ENRUTAMIENTO Y ORQUESTADOR"),
        ],
        "imports_extra": (
            "from .parametros import PARAMETROS, PARAMETROS_ORIGEN\n"
            "from .modulo3 import normalizar_texto_comparacion\n"
            "from .modulo1 import FLUJO_VINCULACION, DOCUMENTOS_POR_FLUJO\n\n"
        ),
    },
    "modulo5.py": {
        "celdas": [
            (91, "# MÓDULO 5 — ESQUEMA Y CONEXIÓN"),
            (93, "# MÓDULO 5 — MOTOR DE DELTAS"),
            (95, "# MÓDULO 5 — MAESTRO DE TERCEROS"),
            (97, "# MÓDULO 5 — CICLO DE CORRECCIÓN DE TRÁMITES"),
            (99, "# MÓDULO 5 — CONSULTA DE TRAZABILIDAD"),
            (101, "# MÓDULO 5 — ORQUESTADOR (integración con el Módulo 4)"),
        ],
        "imports_extra": "import json\nfrom datetime import datetime\n\n",
    },
    "modulo6.py": {
        "celdas": [
            (107, "# MÓDULO 6 — RESTRICCIÓN DE FORMATO DE CARGA"),
            (109, "# MÓDULO 6 — NOMENCLATURA Y ALMACENAMIENTO"),
        ],
        "imports_extra": "",
    },
    "paquetes.py": {
        "celdas": [
            (130, "# PAQUETES DE SALIDA"),
        ],
        "imports_extra": (
            "from .parametros import PARAMETROS\n"
            "from .modulo1 import (\n"
            "    tipo_persona_del_tramite, hallazgos_tributarios, interpretar_ica_bogota,\n"
            "    ACCION_TRIBUTARIA_POR_SEVERIDAD, ACCION_REVISION, ACCION_RECHAZAR,\n"
            ")\n"
            "from .modulo3 import (\n"
            "    consolidar_representantes, consolidar_socios, normalizar_texto_comparacion, comparar_titular_cuenta_bancaria,\n"
            ")\n"
            "from .rut import calcular_dv_nit, validar_tipo_documento\n"
            "import json\nimport re\nfrom datetime import datetime\n\n"
        ),
    },
    "modulo7.py": {
        "celdas": [
            (115, "# MÓDULO 1 (EXT.) — CATÁLOGO DE TIPIFICACIÓN Y DETECTORES DE CALIDAD"),
            (117, "# MÓDULO 1 (EXT.) — CIERRE COMPLETO"),
            (119, "# MÓDULO 1 (EXT.) — PERSISTENCIA DE REVISIÓN MANUAL"),
            (121, "# MÓDULO 1 (EXT.) — DECISIÓN DE REVISIÓN MANUAL"),
            (123, "# MÓDULO 1 (EXT.) — MÉTRICAS DE MEJORA CONTINUA"),
        ],
        "imports_extra": (
            "from .modulo1 import (\n"
            "    TRAMITES, construir_payload_tercero, cerrar_tramite, FLUJO_VINCULACION, motivos_revision_obligatoria,\n"
            ")\n"
            "from .modulo3 import cruzar_documentos\n"
            "from .modulo4 import evaluar_modulo4, motivos_por_paquetes\n"
            "from .modulo5 import conectar_erp, registrar_en_erp, procesar_decision_modulo4\n"
            "from .paquetes import construir_paquetes\n"
            "import re\n"
            "import json\n"
            "from datetime import datetime\n\n"
        ),
    },
}


def celda_fuente(nb, indice, marcador):
    fuente = "".join(nb["cells"][indice]["source"])
    if marcador not in fuente:
        raise AssertionError(
            f"La celda {indice} ya no empieza con el marcador esperado {marcador!r} — el "
            "notebook probablemente se reestructuró (celdas insertadas/movidas) y los índices "
            "en MODULOS de este script quedaron desactualizados. Revisar y corregir a mano."
        )
    return fuente


def main():
    with io.open(NB_PATH, encoding="utf-8") as f:
        nb = json.load(f)

    os.makedirs(SRC_DIR, exist_ok=True)
    init_path = os.path.join(SRC_DIR, "__init__.py")
    if not os.path.exists(init_path):
        io.open(init_path, "w", encoding="utf-8").close()

    for nombre_archivo, cfg in MODULOS.items():
        celdas = cfg["celdas"]
        cuerpo = cfg["imports_extra"] + "\n\n".join(
            celda_fuente(nb, indice, marcador) for indice, marcador in celdas
        )
        contenido = CABECERA.format(celdas=", ".join(str(i) for i, _ in celdas)) + cuerpo
        ruta = os.path.join(SRC_DIR, nombre_archivo)
        with io.open(ruta, "w", encoding="utf-8") as f:
            f.write(contenido)
            if not contenido.endswith("\n"):
                f.write("\n")
        print(f"generado: src/idp_terceros/{nombre_archivo} ({len(celdas)} celdas)")


if __name__ == "__main__":
    main()
