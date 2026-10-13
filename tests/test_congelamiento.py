# -*- coding: utf-8 -*-
"""C4 del plan de cierre de brechas: la evaluación solo corre con el código de la etiqueta evaluacion-congelada."""
import importlib.util
import os
import subprocess

import pytest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_spec = importlib.util.spec_from_file_location("verificar_congelamiento",
                                               os.path.join(RAIZ, "scripts", "evaluacion", "verificar_congelamiento.py"))
vc = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(vc)


def _git(carpeta, *args):
    subprocess.run(["git", "-C", str(carpeta), *args], check=True, capture_output=True)


@pytest.fixture
def repo(tmp_path):
    carpeta = tmp_path / "repo"
    (carpeta / "src").mkdir(parents=True)
    (carpeta / "config").mkdir()
    (carpeta / "docs").mkdir()
    (carpeta / "src" / "modulo.py").write_text("X = 1\n", encoding="utf-8")
    (carpeta / "config" / "parametros.yaml").write_text("umbral: 92\n", encoding="utf-8")
    (carpeta / "Pipeline_IDP_Terceros.ipynb").write_text("{}\n", encoding="utf-8")
    (carpeta / "docs" / "nota.md").write_text("nota\n", encoding="utf-8")
    _git(carpeta, "init", "-q")
    _git(carpeta, "config", "user.email", "autor@ejemplo.test")
    _git(carpeta, "config", "user.name", "Autor de prueba")
    _git(carpeta, "config", "commit.gpgsign", "false")
    _git(carpeta, "add", "-A")
    _git(carpeta, "commit", "-q", "-m", "base")
    return carpeta


def test_sin_etiqueta_no_hay_evaluacion_valida(repo):
    ok, mensajes = vc.verificar(str(repo))
    assert not ok and "No existe la etiqueta" in mensajes[0]


def test_con_la_etiqueta_y_sin_cambios_pasa(repo):
    _git(repo, "tag", vc.ETIQUETA)
    assert vc.verificar(str(repo)) == (True, [])


def test_cambiar_el_codigo_sin_confirmar_bloquea(repo):
    _git(repo, "tag", vc.ETIQUETA)
    (repo / "src" / "modulo.py").write_text("X = 2\n", encoding="utf-8")
    ok, mensajes = vc.verificar(str(repo))
    assert not ok and any("src/modulo.py" in m for m in mensajes)


def test_cambiar_el_codigo_y_confirmarlo_tambien_bloquea(repo):
    _git(repo, "tag", vc.ETIQUETA)
    (repo / "Pipeline_IDP_Terceros.ipynb").write_text('{"cells": []}\n', encoding="utf-8")
    _git(repo, "commit", "-q", "-am", "cambio posterior a la etiqueta")
    ok, mensajes = vc.verificar(str(repo))
    assert not ok and any("Pipeline_IDP_Terceros.ipynb" in m for m in mensajes)


def test_cambiar_un_parametro_bloquea_porque_cambia_los_resultados(repo):
    _git(repo, "tag", vc.ETIQUETA)
    (repo / "config" / "parametros.yaml").write_text("umbral: 95\n", encoding="utf-8")
    assert not vc.verificar(str(repo))[0]


def test_un_archivo_nuevo_dentro_de_las_rutas_congeladas_bloquea(repo):
    _git(repo, "tag", vc.ETIQUETA)
    (repo / "src" / "nuevo.py").write_text("Y = 1\n", encoding="utf-8")
    ok, mensajes = vc.verificar(str(repo))
    assert not ok and any("src/nuevo.py" in m for m in mensajes)


def test_se_puede_trabajar_en_docs_y_en_los_scripts_de_evaluacion(repo):
    _git(repo, "tag", vc.ETIQUETA)
    (repo / "docs" / "nota.md").write_text("otra nota\n", encoding="utf-8")
    (repo / "docs" / "nueva.md").write_text("nueva\n", encoding="utf-8")
    assert vc.verificar(str(repo)) == (True, [])


def test_exigir_aborta_con_codigo_2_y_devuelve_el_commit_si_coincide(repo, capsys):
    with pytest.raises(SystemExit) as e:
        vc.exigir(str(repo))
    assert e.value.code == 2 and "EVALUACIÓN BLOQUEADA" in capsys.readouterr().err
    _git(repo, "tag", vc.ETIQUETA)
    commit = vc.exigir(str(repo))
    assert len(commit) == 40
