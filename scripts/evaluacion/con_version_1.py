# -*- coding: utf-8 -*-
"""
Corre un script de evaluación con el código de la versión 1 del prototipo (etiqueta `evaluacion-congelada`), la de la medición
de tiempos (revisión de la asesora, R20: no se hacen mediciones nuevas y la tesis se sostiene solo con la versión 1).

El repositorio conserva en src/ la versión 2, que no se modifica. Este programa saca una copia de la etiqueta en una carpeta
temporal (git worktree), fija la variable IDP_CODIGO con su ruta, corre el comando en la raíz del repositorio (los datos, el kit y
los resultados son los del repositorio) y retira la copia al terminar. Los scripts de evaluación importan el prototipo de
IDP_CODIGO y verificar_congelamiento comprueba esa copia contra la etiqueta.

Son corridas deterministas del código con documentos sintéticos o con los datos ya recogidos; no son mediciones nuevas.

Uso:
    python scripts/evaluacion/con_version_1.py SCRIPT.py [argumentos...]
Devuelve el código de salida del script.
"""
import os
import shutil
import subprocess
import sys
import tempfile

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
ETIQUETA = "evaluacion-congelada"


def _git(repo, *args, check=True):
    return subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True, encoding="utf-8", check=check)


def correr(comando, repo=RAIZ, etiqueta=ETIQUETA, capturar=False):
    """Corre `python COMANDO...` en `repo` con IDP_CODIGO apuntando a una copia de `etiqueta`; devuelve el CompletedProcess."""
    tmp = tempfile.mkdtemp(prefix="version_1_")
    copia = os.path.join(tmp, "codigo")
    try:
        _git(repo, "worktree", "add", "--detach", copia, f"{etiqueta}^{{commit}}")
        entorno = dict(os.environ, IDP_CODIGO=copia, PYTHONIOENCODING="utf-8")
        return subprocess.run([sys.executable, "-X", "utf8"] + list(comando), cwd=repo, env=entorno,
                              capture_output=capturar, text=capturar, encoding="utf-8" if capturar else None)
    finally:
        # la copia solo tiene archivos versionados y cachés de Python: retirarla no toca el repositorio ni los datos
        _git(repo, "worktree", "remove", "--force", copia, check=False)
        _git(repo, "worktree", "prune", check=False)
        shutil.rmtree(tmp, ignore_errors=True)


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 1
    return correr(argv).returncode


if __name__ == "__main__":
    sys.exit(main())
