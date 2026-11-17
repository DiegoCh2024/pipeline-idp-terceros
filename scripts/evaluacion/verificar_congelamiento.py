# -*- coding: utf-8 -*-
"""
Comprueba que el código que se va a evaluar es exactamente el de la etiqueta git `evaluacion-congelada-v2` (C4 del plan de
cierre de brechas). Toda corrida de evaluación lo llama primero y aborta si algo cambió, porque medir con código que sigue
cambiando repite el sobreajuste que el conjunto reservado existe para evitar.

Se compara el árbol de trabajo (no solo el commit) contra la etiqueta para src/, el cuaderno y config/: un cambio sin
confirmar también cuenta, y un archivo nuevo dentro de esas rutas también.

Uso:
    python scripts/evaluacion/verificar_congelamiento.py
Termina con código 0 si el código coincide, y con 2 si no.
"""
import os
import subprocess
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
# La etiqueta `evaluacion-congelada` (15 oct 2026) marca la versión 1, con la que se hizo la medición de tiempos del 16 nov.
# El 16 nov se corrigieron C6 y T11 por decisión del autor, antes de abrir el conjunto de prueba (docs/plan-cierre-brechas.md),
# y el conjunto de prueba se evalúa con la versión 2.
ETIQUETA = "evaluacion-congelada-v2"
RUTAS_CONGELADAS = ["src", "Pipeline_IDP_Terceros.ipynb", "config"]


def _git(ruta_repo, *args):
    return subprocess.run(["git", "-C", ruta_repo, *args], capture_output=True, text=True, encoding="utf-8")


def verificar(ruta_repo=RAIZ, etiqueta=ETIQUETA, rutas=RUTAS_CONGELADAS):
    """(ok, mensajes). ok es True solo si la etiqueta existe y las rutas congeladas son idénticas a ella."""
    if _git(ruta_repo, "rev-parse", "-q", "--verify", f"refs/tags/{etiqueta}").returncode != 0:
        return False, [f"No existe la etiqueta {etiqueta}. Se crea cuando el código queda listo para evaluarse "
                       f"(git tag {etiqueta}); hasta entonces no hay evaluación válida."]
    mensajes = []
    cambiados = _git(ruta_repo, "diff", "--name-only", etiqueta, "--", *rutas).stdout.split()
    nuevos = _git(ruta_repo, "ls-files", "--others", "--exclude-standard", "--", *rutas).stdout.split()
    mensajes += [f"cambiado desde la etiqueta: {a}" for a in cambiados]
    mensajes += [f"archivo nuevo sin versionar: {a}" for a in nuevos]
    return (not mensajes), mensajes


def exigir(ruta_repo=RAIZ, etiqueta=ETIQUETA, rutas=RUTAS_CONGELADAS):
    """Aborta el programa (código 2) si el código no coincide con la etiqueta; devuelve el commit de la etiqueta si coincide."""
    ok, mensajes = verificar(ruta_repo, etiqueta, rutas)
    if not ok:
        print("EVALUACIÓN BLOQUEADA: el código no es el de la etiqueta " + etiqueta, file=sys.stderr)
        for m in mensajes:
            print("  - " + m, file=sys.stderr)
        raise SystemExit(2)
    return _git(ruta_repo, "rev-parse", f"{etiqueta}^{{commit}}").stdout.strip()


def main(argv=None):
    ok, mensajes = verificar()
    if ok:
        print(f"El código coincide con la etiqueta {ETIQUETA} ({_git(RAIZ, 'rev-parse', '--short', ETIQUETA).stdout.strip()}).")
        return 0
    for m in mensajes:
        print(m)
    return 2


if __name__ == "__main__":
    sys.exit(main())
