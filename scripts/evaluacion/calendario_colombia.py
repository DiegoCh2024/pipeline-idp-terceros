# -*- coding: utf-8 -*-
"""
Calendario de festivos de Colombia (Ley 51 de 1983, «Ley Emiliani») y días hábiles.

Los festivos son de tres clases:
  fijos            1 de enero, 1 de mayo, 20 de julio, 7 de agosto, 8 y 25 de diciembre;
  trasladados      6 de enero, 19 de marzo, 29 de junio, 15 de agosto, 12 de octubre, 1 y 11 de noviembre: si no caen en lunes,
                   pasan al lunes siguiente;
  de Semana Santa  jueves y viernes santos (fijos respecto de la Pascua) y tres festivos que pasan al lunes: Ascensión
                   (Pascua + 43 días), Corpus Christi (Pascua + 64) y Sagrado Corazón (Pascua + 71).
Dos festivos que caen el mismo día cuentan una vez.

Sábados y domingos no son hábiles.
"""
from datetime import date, timedelta


def pascua(anio):
    """Domingo de Pascua (algoritmo gregoriano de Meeus/Jones/Butcher)."""
    a, b, c = anio % 19, anio // 100, anio % 100
    d, e = b // 4, b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    mes = (h + l - 7 * m + 114) // 31
    dia = (h + l - 7 * m + 114) % 31 + 1
    return date(anio, mes, dia)


def _al_lunes_siguiente(f):
    return f + timedelta(days=(7 - f.weekday()) % 7)


def festivos(anio):
    """Conjunto de fechas festivas del año."""
    p = pascua(anio)
    lista = {date(anio, 1, 1), date(anio, 5, 1), date(anio, 7, 20), date(anio, 8, 7), date(anio, 12, 8), date(anio, 12, 25),
             p - timedelta(days=3), p - timedelta(days=2)}
    for mes, dia in ((1, 6), (3, 19), (6, 29), (8, 15), (10, 12), (11, 1), (11, 11)):
        lista.add(_al_lunes_siguiente(date(anio, mes, dia)))
    for dias in (39, 60, 68):                      # Ascensión, Corpus Christi, Sagrado Corazón: pasan al lunes
        lista.add(_al_lunes_siguiente(p + timedelta(days=dias)))
    return lista


def es_habil(f):
    return f.weekday() < 5 and f not in festivos(f.year)


def dias_del_mes(anio, mes):
    siguiente = date(anio + (mes == 12), mes % 12 + 1, 1)
    return (siguiente - date(anio, mes, 1)).days


def dias_habiles_del_mes(anio, mes):
    return [date(anio, mes, d) for d in range(1, dias_del_mes(anio, mes) + 1) if es_habil(date(anio, mes, d))]


def inicio_de_los_ultimos_n_habiles(anio, mes, n):
    """Primer día de la ventana que va desde el n-ésimo día hábil contado desde el final del mes hasta el último día del mes."""
    habiles = dias_habiles_del_mes(anio, mes)
    if len(habiles) < n:
        return date(anio, mes, 1)
    return habiles[-n]
