# -*- coding: utf-8 -*-
"""A3: la reproducción integral también corre en la copia pública del repositorio.

La versión pública no trae informe/ (la tesis y sus figuras), ni el lector del formulario de la plataforma, ni el historial completo
de git: el commit con que se armó el kit (d1ba2e0) solo está en el repositorio privado, y en el público está su gemelo (1360a91), con
el mismo código. reproducir_todo.py debe usar el gemelo cuando el original no existe y declarar, con su motivo, los pasos que
necesitan algo del repositorio privado, en lugar de fallar.
"""
import importlib.util
import os

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _rt():
    spec = importlib.util.spec_from_file_location("rt_a3", os.path.join(RAIZ, "scripts", "evaluacion", "reproducir_todo.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_a3_el_commit_del_generador_tiene_gemelo_publico_con_el_mismo_codigo():
    rt = _rt()
    assert rt.GEMELOS_PUBLICOS == {"d1ba2e0": "1360a91"}


def test_a3_usa_el_commit_original_si_existe(monkeypatch):
    rt = _rt()
    monkeypatch.setattr(rt, "existe_commit", lambda c, cwd=None: True)
    assert rt.commit_disponible("d1ba2e0") == "d1ba2e0"


def test_a3_usa_el_gemelo_publico_si_el_original_no_existe(monkeypatch):
    rt = _rt()
    monkeypatch.setattr(rt, "existe_commit", lambda c, cwd=None: c == "1360a91")
    assert rt.commit_disponible("d1ba2e0") == "1360a91"


def test_a3_sin_original_ni_gemelo_falla_con_un_mensaje_claro(monkeypatch):
    rt = _rt()
    monkeypatch.setattr(rt, "existe_commit", lambda c, cwd=None: False)
    try:
        rt.commit_disponible("d1ba2e0")
    except RuntimeError as e:
        assert "d1ba2e0" in str(e)
    else:
        raise AssertionError("debía fallar")


def test_a3_un_programa_que_no_esta_en_la_copia_no_se_corre_y_se_dice_por_que(tmp_path):
    rt = _rt()
    corre, motivo = rt.paso_disponible("Figura del flujo de inclusión", ["informe/herramientas/figuras_108.py"], str(tmp_path),
                                       historial_completo=True)
    assert not corre and "repositorio privado" in motivo


def test_a3_un_programa_que_esta_en_la_copia_se_corre(tmp_path):
    rt = _rt()
    (tmp_path / "scripts" / "evaluacion").mkdir(parents=True)
    (tmp_path / "scripts" / "evaluacion" / "intervalos_kit.py").write_text("", encoding="utf-8")
    assert rt.paso_disponible("Intervalos de Wilson del kit", ["scripts/evaluacion/intervalos_kit.py"], str(tmp_path),
                              historial_completo=False) == (True, "")


def test_a3_el_registro_de_desviaciones_necesita_el_historial_completo(tmp_path):
    rt = _rt()
    (tmp_path / "scripts" / "evaluacion").mkdir(parents=True)
    (tmp_path / "scripts" / "evaluacion" / "registro_desviaciones.py").write_text("", encoding="utf-8")
    corre, motivo = rt.paso_disponible("Registro de desviaciones", ["scripts/evaluacion/registro_desviaciones.py"], str(tmp_path),
                                       historial_completo=False)
    assert not corre and "historial" in motivo
    assert rt.paso_disponible("Registro de desviaciones", ["scripts/evaluacion/registro_desviaciones.py"], str(tmp_path),
                              historial_completo=True) == (True, "")


def test_a3_el_informe_lista_los_pasos_que_no_se_corrieron_con_su_motivo():
    rt = _rt()
    r = {"commit": "0123456789abcdef", "etiqueta": "evaluacion-congelada", "commit_del_generador": "1360a91",
         "pasos": [{"paso": "Clasificación", "comando": "python x.py", "codigo": 0, "segundos": 1.0, "salida": ""},
                   {"paso": "Figura del flujo de inclusión", "comando": "python informe/herramientas/figuras_108.py",
                    "codigo": None, "segundos": 0, "salida": "", "motivo": "el programa está en el repositorio privado"}],
         "kit": {"verdad_kit.json": True}, "distintos": [], "nuevos": [], "externos": []}
    md = rt.informe_md(r)
    assert "Figura del flujo de inclusión" in md and "no se corrió" in md and "repositorio privado" in md
    assert "1360a91" in md


class _Resultado:
    def __init__(self, codigo):
        self.returncode = codigo


def test_a3_el_historial_es_completo_solo_si_el_commit_del_kit_es_antecesor_del_reproducido(monkeypatch):
    # en un clon local el objeto puede existir sin pertenecer al historial: no basta con que exista
    rt = _rt()
    llamadas = []

    def git(*args, cwd=None, check=True):
        llamadas.append(args)
        return _Resultado(0 if args[:2] == ("merge-base", "--is-ancestor") and args[2] == "d1ba2e0" and args[3] == "abc" else 1)
    monkeypatch.setattr(rt, "_git", git)
    assert rt.historial_completo("d1ba2e0", "abc") is True
    assert rt.historial_completo("d1ba2e0", "otro") is False
    assert all(a[:2] == ("merge-base", "--is-ancestor") for a in llamadas)
