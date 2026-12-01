# -*- coding: utf-8 -*-
"""Revisión de la asesora del 27 de noviembre de 2026, tarea R16: reproducción integral desde una copia limpia."""
import importlib.util
import os

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _rt():
    spec = importlib.util.spec_from_file_location("rt_r16", os.path.join(RAIZ, "scripts", "evaluacion", "reproducir_todo.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_r16_huella_de_carpeta_no_depende_del_orden_ni_de_los_excluidos(tmp_path):
    rt = _rt()
    (tmp_path / "b.json").write_text("2", encoding="utf-8")
    (tmp_path / "a.json").write_text("1", encoding="utf-8")
    (tmp_path / "entorno.json").write_text("máquina", encoding="utf-8")
    h1 = rt.huella_de_carpeta(str(tmp_path), "*.json", excluir=("entorno.json",))
    (tmp_path / "entorno.json").write_text("otra máquina", encoding="utf-8")
    assert rt.huella_de_carpeta(str(tmp_path), "*.json", excluir=("entorno.json",)) == h1
    (tmp_path / "a.json").write_text("cambió", encoding="utf-8")
    assert rt.huella_de_carpeta(str(tmp_path), "*.json", excluir=("entorno.json",)) != h1


def test_r16_estado_de_git_separa_cambiados_y_nuevos():
    rt = _rt()
    porcelana = " M resultados/a.md\n?? resultados/b.md\nM  docs/c.md\n"
    assert rt.clasificar_estado(porcelana) == {"distintos": ["docs/c.md", "resultados/a.md"], "nuevos": ["resultados/b.md"]}
    assert rt.clasificar_estado("") == {"distintos": [], "nuevos": []}


def test_r16_cada_externo_dice_que_resultados_dependen_de_el_y_por_que_no_se_publica():
    rt = _rt()
    for e in rt.EXTERNOS:
        assert e["resultados"] and e["motivo"] and e["nombre"]
