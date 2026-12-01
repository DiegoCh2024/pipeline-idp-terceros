# -*- coding: utf-8 -*-
"""Revisión de la asesora, R20: no se hacen mediciones nuevas y la tesis se sostiene solo con la versión 1 del prototipo
(etiqueta evaluacion-congelada), la de la medición de tiempos. Los resultados que se obtuvieron con la versión 2 se regeneran con la
versión 1, sin tocar src/: los scripts de evaluación toman el código del prototipo de la copia que indica IDP_CODIGO, y
con_version_1.py prepara esa copia desde la etiqueta."""
import importlib.util
import io
import json
import os
import re
import subprocess
import sys

import pytest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EVAL = os.path.join(RAIZ, "scripts", "evaluacion")


def _cargar(nombre, archivo):
    spec = importlib.util.spec_from_file_location(nombre, os.path.join(EVAL, archivo))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def _git(carpeta, *args):
    subprocess.run(["git", "-C", str(carpeta), *args], check=True, capture_output=True)


@pytest.fixture
def repo(tmp_path):
    """Repositorio con la etiqueta de la versión 1 y un cambio posterior del código (como la versión 2)."""
    carpeta = tmp_path / "repo"
    (carpeta / "src").mkdir(parents=True)
    (carpeta / "config").mkdir()
    (carpeta / "src" / "modulo.py").write_text("X = 1\n", encoding="utf-8")
    (carpeta / "config" / "parametros.yaml").write_text("umbral: 92\n", encoding="utf-8")
    (carpeta / "Pipeline_IDP_Terceros.ipynb").write_text("{}\n", encoding="utf-8")
    _git(carpeta, "init", "-q")
    _git(carpeta, "config", "user.email", "autor@ejemplo.test")
    _git(carpeta, "config", "user.name", "Autor de prueba")
    _git(carpeta, "config", "commit.gpgsign", "false")
    _git(carpeta, "add", "-A")
    _git(carpeta, "commit", "-q", "-m", "version 1")
    _git(carpeta, "tag", "evaluacion-congelada")
    (carpeta / "src" / "modulo.py").write_text("X = 2\n", encoding="utf-8")
    _git(carpeta, "commit", "-q", "-am", "version 2")
    return carpeta


def test_la_version_evaluada_es_la_1():
    vc = _cargar("vc_r20", "verificar_congelamiento.py")
    assert vc.ETIQUETA == "evaluacion-congelada"
    assert vc.CARPETA_SALIDAS == "8_json_prototipo_v1"


def test_idp_codigo_elige_la_copia_del_codigo_que_se_verifica(repo, monkeypatch):
    monkeypatch.setenv("IDP_CODIGO", str(repo))
    vc = _cargar("vc_r20_env", "verificar_congelamiento.py")
    assert vc.CODIGO == str(repo)
    assert vc.verificar()[0] is False          # el árbol de trabajo tiene X = 2: no es la versión 1
    _git(repo, "checkout", "-q", "evaluacion-congelada", "--", "src")
    assert vc.verificar() == (True, [])
    assert vc.codigo_congelado() is True


def test_sin_idp_codigo_se_usa_el_codigo_del_repositorio(monkeypatch):
    monkeypatch.delenv("IDP_CODIGO", raising=False)
    vc = _cargar("vc_r20_sin_env", "verificar_congelamiento.py")
    assert vc.CODIGO == vc.RAIZ


def test_con_version_1_corre_el_comando_con_el_codigo_de_la_etiqueta_y_retira_la_copia(repo, tmp_path):
    cv1 = _cargar("cv1_r20", "con_version_1.py")
    script = tmp_path / "leer.py"
    script.write_text("import os\nprint(open(os.path.join(os.environ['IDP_CODIGO'], 'src', 'modulo.py')).read().strip())\n",
                      encoding="utf-8")
    r = cv1.correr([str(script)], repo=str(repo), capturar=True)
    assert r.returncode == 0 and r.stdout.strip() == "X = 1"
    listado = subprocess.run(["git", "-C", str(repo), "worktree", "list"], capture_output=True, text=True).stdout
    assert len(listado.strip().splitlines()) == 1           # la copia temporal se retiró
    assert (repo / "src" / "modulo.py").read_text(encoding="utf-8") == "X = 2\n"   # el repositorio no se tocó


def test_ningun_script_de_evaluacion_fija_el_codigo_del_repositorio():
    """Todo script que importa el prototipo lo toma de IDP_CODIGO (o del repositorio si no se indica). El generador del kit se
    corre con el código del commit con que se armó el kit, no con el prototipo evaluado, y queda fuera."""
    fijos = []
    for nombre in sorted(os.listdir(EVAL)):
        if not nombre.endswith(".py") or nombre in ("armar_kit_medicion.py",):
            continue
        texto = io.open(os.path.join(EVAL, nombre), encoding="utf-8").read()
        if 'os.path.join(RAIZ, "src")' in texto or 'os.path.join(os.getcwd(), "src")' in texto:
            fijos.append(nombre)
    assert fijos == ["equivalencia_versiones.py"]   # registro histórico de la comparación de versiones; no se vuelve a correr


def test_ningun_script_de_evaluacion_exige_la_version_2():
    con_v2 = []
    for nombre in sorted(os.listdir(EVAL)):
        if not nombre.endswith(".py") or nombre in ("equivalencia_versiones.py", "reproducir_con_v2.py"):
            continue
        texto = io.open(os.path.join(EVAL, nombre), encoding="utf-8").read()
        if re.search(r'ETIQUETA\s*=\s*"evaluacion-congelada-v2"', texto) or "8_json_prototipo_v2" in texto:
            con_v2.append(nombre)
    assert con_v2 == []


def test_las_salidas_del_kit_se_leen_de_la_carpeta_de_la_version_1():
    se = _cargar("se_r20", "sensibilidad_exactitud.py")
    assert os.path.basename(se.JSON_PROTOTIPO) == "8_json_prototipo_v1"
    rt = _cargar("rt_r20", "reproducir_todo.py")
    assert rt.ETIQUETA == "evaluacion-congelada"


@pytest.fixture(scope="module")
def codigo_v1(tmp_path_factory):
    """src/ de la etiqueta de la versión 1, extraído con git archive (sin copia de trabajo de git)."""
    import tarfile
    destino = tmp_path_factory.mktemp("codigo_v1")
    datos = subprocess.run(["git", "-C", RAIZ, "archive", "evaluacion-congelada", "src"], capture_output=True, check=True).stdout
    with tarfile.open(fileobj=io.BytesIO(datos)) as t:
        t.extractall(destino, filter="data")
    return destino


def _scripts_con_prototipo():
    return sorted(n for n in os.listdir(EVAL) if n.endswith(".py")
                  and 'os.environ.get("IDP_CODIGO") or RAIZ, "src")' in io.open(os.path.join(EVAL, n), encoding="utf-8").read())


@pytest.mark.parametrize("nombre", _scripts_con_prototipo())
def test_con_idp_codigo_el_prototipo_sale_solo_de_esa_copia(codigo_v1, nombre):
    """Aunque el script importe el generador sintético (que agrega el src/ del repositorio al importarse), todo módulo del
    prototipo debe salir de la copia indicada: si no, un resultado rotulado con la versión 1 se calcularía con la 2."""
    programa = ("import importlib.util, os, sys\n"
                f"spec = importlib.util.spec_from_file_location('m', r'{os.path.join(EVAL, nombre)}')\n"
                "m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)\n"
                "import idp_terceros.certificacion_bancaria, idp_terceros.modulo1, idp_terceros.rut\n"
                "print('\\n'.join(sorted({os.path.dirname(x.__file__) for k, x in list(sys.modules.items())\n"
                "                         if k.split('.')[0] == 'idp_terceros' and getattr(x, '__file__', None)})))\n")
    r = subprocess.run([sys.executable, "-X", "utf8", "-c", programa], cwd=RAIZ, capture_output=True, text=True,
                       encoding="utf-8", env=dict(os.environ, IDP_CODIGO=str(codigo_v1), PYTHONIOENCODING="utf-8"))
    assert r.returncode == 0, r.stderr[-600:]
    carpetas = r.stdout.split("\n")
    carpetas = [c for c in carpetas if c.strip()]
    assert carpetas and all(os.path.normcase(c).startswith(os.path.normcase(str(codigo_v1))) for c in carpetas), carpetas


def test_extraer_kit_corre_el_programa_de_extraccion_de_la_copia_del_codigo(tmp_path):
    """La extracción del kit la hace scripts/evaluar_oe4.py tal como quedó en la copia de la versión 1, con su propio prototipo."""
    codigo = tmp_path / "codigo"
    (codigo / "scripts").mkdir(parents=True)
    (codigo / "scripts" / "evaluar_oe4.py").write_text(
        "import os, sys\n"
        "open(os.path.join(sys.argv[4], 'quien.txt'), 'w').write(os.path.abspath(__file__) + '|' + ' '.join(sys.argv[1:4]))\n",
        encoding="utf-8")
    salida = tmp_path / "salidas"
    salida.mkdir()
    r = subprocess.run([sys.executable, os.path.join(EVAL, "extraer_kit.py"), "hoja.xlsx", "pdfs", str(salida),
                        "--sin-verificar"], env=dict(os.environ, IDP_CODIGO=str(codigo)), capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    quien, args = (salida / "quien.txt").read_text().split("|")
    assert quien == str(codigo / "scripts" / "evaluar_oe4.py")
    assert args.split()[0] == "extraer" and os.path.isabs(args.split()[1])


def test_el_registro_de_desviaciones_no_trae_la_version_2_ni_la_prueba_de_desafio():
    rd = _cargar("rd_r20", "registro_desviaciones.py")
    c = rd.cifras()
    desv = rd.tabla_desviaciones(c)
    previstos, modificados, post_hoc = rd.tabla_origen()
    criterios = rd.tabla_criterios(c)
    texto = " ".join(str(x) for fila in desv + previstos + modificados + post_hoc + criterios for x in fila)
    assert "versión 2" not in texto and "desafío" not in texto and "R05" not in texto
    assert all(len(f) == 3 for f in criterios)                  # criterio, kit de la medición, estado
    cv1 = json.load(io.open(os.path.join(RAIZ, "resultados", "causales_sembradas_v1.json"), encoding="utf-8"))
    otro = cv1["por_causal"]["Documento de otro tipo"]
    fila = next(f for f in desv if "certificación bancaria" in f[0])
    assert f"{otro['detectados']} de {otro['casos']}" in fila[3]


def test_las_causales_registran_en_que_casilla_se_sembro_cada_caso():
    """Para decir cuántos documentos de otro tipo de cada casilla detectó la versión 1 hace falta el denominador por casilla."""
    cs = _cargar("cs_r20", "causales_sembradas.py")
    assert cs.casilla_del_defecto("Documento de otro tipo", 102) == "RUT"
    assert cs.casilla_del_defecto("Documento de otro tipo", 103) == "Certificado de cámara"
    assert cs.casilla_del_defecto("Documento de otro tipo", 104) == "Certificación bancaria"
    assert cs.casilla_del_defecto("NIT distinto entre documentos", 7) == "Certificado de cámara"
    assert cs.casilla_del_defecto(cs.CONTROL, 5) is None
    r = json.load(io.open(os.path.join(RAIZ, "resultados", "causales_sembradas_v1.json"), encoding="utf-8"))
    for causal, v in r["por_causal"].items():
        if causal in cs.CAUSALES:
            assert sum(v["casos_por_documento"].values()) == v["casos"]
            assert all(v["por_documento"].get(d, 0) <= n for d, n in v["casos_por_documento"].items())


def test_la_viabilidad_cita_el_registro_de_la_demostracion_en_colab():
    """El criterio de viabilidad decía que la corrida en Colab no dejó registro; la demostración del 30 de noviembre lo deja."""
    rd = _cargar("rd_demo", "registro_desviaciones.py")
    fila = next(f for f in rd.tabla_criterios(rd.cifras()) if f[0].startswith("Viabilidad"))
    assert "demostracion_colab_2026-11-30.md" in fila[1]
    assert "no dejó registro" not in fila[2]
    assert os.path.exists(os.path.join(RAIZ, "resultados", "demostracion_colab_2026-11-30.md"))


def test_reproducir_con_v1_corre_los_scripts_de_la_copia_de_la_version_1(monkeypatch, tmp_path):
    monkeypatch.setenv("IDP_CODIGO", str(tmp_path))
    r1 = _cargar("r1_r20", "reproducir_con_v1.py")
    assert r1.script_del_codigo("casos_sembrados.py") == os.path.join(str(tmp_path), "scripts", "casos_sembrados.py")
    assert r1.SALIDA.endswith(os.path.join("resultados", "reproduccion_v1"))
