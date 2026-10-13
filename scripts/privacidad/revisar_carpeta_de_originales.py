# -*- coding: utf-8 -*-
"""
Revisa la higiene de la carpeta donde se guardan los documentos originales con datos de terceros (los que los proveedores
autorizaron para fines académicos y que deben protegerse): que no esté donde se divulgue sin querer.

Comprueba:
  - que no esté dentro del repositorio de código;
  - que no esté dentro de una carpeta que se sincroniza con la nube (OneDrive, Dropbox, Google Drive, iCloud, Box, MEGA, pCloud, Sync);
  - que ningún nombre de archivo o de carpeta traiga un NIT, una cédula o un correo (los archivos se llaman con su código: D001, P01);
  - que solo haya tipos de archivo esperados (PDF, imágenes, texto de la lista de identificadores).
Informa el número de orden del archivo y el motivo; nunca imprime un nombre que podría ser un dato personal.

No puede saber si la carpeta está cifrada: cifrarla (BitLocker o un contenedor cifrado) y borrar los originales al terminar sigue
siendo tarea de quien los guarda.

Uso:
    python scripts/privacidad/revisar_carpeta_de_originales.py D:/privado/originales
Termina con código 1 si encuentra algo, 0 si no.
"""
import argparse
import os
import re
import subprocess
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))

CARPETAS_SINCRONIZADAS = ("onedrive", "dropbox", "google drive", "googledrive", "my drive", "mi unidad", "icloud", "box sync",
                          "box", "mega", "mega sync", "pcloud", "sync", "nextcloud", "owncloud")
EXTENSIONES_ESPERADAS = {".pdf", ".png", ".jpg", ".jpeg", ".tif", ".tiff", ".txt", ".csv", ".xlsx", ".json", ".yaml", ".yml"}
PATRON_NUMERO = re.compile(r"(?<!\d)\d{6,}(?!\d)")
PATRON_NIT = re.compile(r"\d{1,3}(?:[.\s]\d{3}){2,}")      # 900.123.456 o 52.123.456, con puntos o espacios
PATRON_CORREO = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")


def _en_carpeta_sincronizada(ruta):
    partes = [p.lower() for p in os.path.abspath(ruta).replace("\\", "/").split("/")]
    # Una carpeta del usuario llamada «OneDrive - Empresa» también cuenta
    return [p for p in partes if p in CARPETAS_SINCRONIZADAS or p.startswith("onedrive")]


def _dentro_del_repositorio(ruta):
    ruta = os.path.abspath(ruta)
    try:
        r = subprocess.run(["git", "-C", ruta if os.path.isdir(ruta) else os.path.dirname(ruta), "rev-parse", "--show-toplevel"],
                           capture_output=True, text=True)
    except OSError:
        return None
    return r.stdout.strip() or None if r.returncode == 0 else None


def revisar(carpeta):
    """Lista de (n.º de archivo o '-', motivo). Sin nombres de archivo en los mensajes."""
    problemas = []
    if not os.path.isdir(carpeta):
        return [("-", "la carpeta no existe")]
    raiz_git = _dentro_del_repositorio(carpeta)
    if raiz_git:
        problemas.append(("-", "la carpeta está dentro de un repositorio de git: los originales no se versionan ni deben estar en el árbol de trabajo"))
    sincronizadas = _en_carpeta_sincronizada(carpeta)
    if sincronizadas:
        problemas.append(("-", "la ruta pasa por una carpeta que se sincroniza con la nube: los originales saldrían del equipo sin que nadie lo decida"))
    orden = 0
    for base, carpetas, archivos in os.walk(carpeta):
        for nombre in carpetas + archivos:
            orden += 1
            es_archivo = nombre in archivos
            if PATRON_NUMERO.search(nombre) or PATRON_NIT.search(nombre):
                problemas.append((f"#{orden}", "el nombre trae una secuencia de 6 o más dígitos (¿NIT o cédula?): nombre con el código del documento"))
            if PATRON_CORREO.search(nombre):
                problemas.append((f"#{orden}", "el nombre trae un correo electrónico"))
            if es_archivo and os.path.splitext(nombre)[1].lower() not in EXTENSIONES_ESPERADAS:
                problemas.append((f"#{orden}", "tipo de archivo inesperado en la carpeta de originales"))
    return problemas


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("carpeta")
    args = parser.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    problemas = revisar(args.carpeta)
    for orden, motivo in problemas:
        print(f"{orden}  {motivo}")
    print(f"\n{len(problemas)} problema(s). Recuerde cifrar la carpeta y borrar los originales al terminar.")
    return 1 if problemas else 0


if __name__ == "__main__":
    sys.exit(main())
