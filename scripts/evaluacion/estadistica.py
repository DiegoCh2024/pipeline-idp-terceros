# -*- coding: utf-8 -*-
"""
Estadística de las fases de evaluación (C1 a C3, M4 y M5 del plan de cierre de brechas), en Python puro más NumPy opcional:
sin scipy, para que corra igual en el equipo local y en Colab.

Cada función se prueba contra valores conocidos en tests/test_evaluacion_estadistica.py.
"""
import math
import random
from statistics import NormalDist, mean, median, stdev

Z95 = NormalDist().inv_cdf(0.975)


# ---------------------------------------------------------------------------------------------
# Intervalos
# ---------------------------------------------------------------------------------------------

def wilson(aciertos, n, z=Z95):
    """Intervalo de Wilson para una proporción: (inferior, superior), o (None, None) si n = 0."""
    if n == 0:
        return None, None
    p = aciertos / n
    denominador = 1 + z * z / n
    centro = (p + z * z / (2 * n)) / denominador
    mitad = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denominador
    return max(0.0, centro - mitad), min(1.0, centro + mitad)


def percentil(ordenados, q):
    """Percentil q (0 a 1) con interpolación lineal sobre una lista ya ordenada."""
    if not ordenados:
        return None
    posicion = q * (len(ordenados) - 1)
    bajo, alto = int(math.floor(posicion)), int(math.ceil(posicion))
    return ordenados[bajo] + (ordenados[alto] - ordenados[bajo]) * (posicion - bajo)


def bootstrap(unidades, estadistico, remuestreos=2000, semilla=2026, nivel=0.95):
    """Intervalo percentil por bootstrap. `unidades` son los elementos que se remuestrean (documentos, trámites, pares) y
    `estadistico(lista)` devuelve un número o None. La semilla fija hace repetible el intervalo."""
    unidades = list(unidades)
    n = len(unidades)
    if n == 0:
        return None, None
    rng = random.Random(semilla)
    valores = []
    for _ in range(remuestreos):
        v = estadistico([unidades[rng.randrange(n)] for _ in range(n)])
        if v is not None:
            valores.append(v)
    valores.sort()
    cola = (1 - nivel) / 2
    return percentil(valores, cola), percentil(valores, 1 - cola)


# ---------------------------------------------------------------------------------------------
# Pruebas de hipótesis
# ---------------------------------------------------------------------------------------------

def _log_binomial(k, n, p):
    return math.lgamma(n + 1) - math.lgamma(k + 1) - math.lgamma(n - k + 1) + k * math.log(p) + (n - k) * math.log(1 - p)


def prueba_binomial(k, n, p0=0.5):
    """Valor p exacto bilateral (método de la suma de probabilidades menores o iguales a la observada)."""
    if not 0 < p0 < 1:
        raise ValueError("p0 debe estar entre 0 y 1")
    observada = _log_binomial(k, n, p0)
    total = 0.0
    for i in range(n + 1):
        lp = _log_binomial(i, n, p0)
        if lp <= observada + 1e-7:
            total += math.exp(lp)
    return min(1.0, total)


def _gamma_incompleta_superior_regularizada(a, x):
    """Q(a, x) = Γ(a, x) / Γ(a): serie para x < a + 1 y fracción continua para el resto."""
    if x <= 0:
        return 1.0
    if x < a + 1:
        suma = termino = 1.0 / a
        n = a
        for _ in range(1000):
            n += 1
            termino *= x / n
            suma += termino
            if abs(termino) < abs(suma) * 1e-15:
                break
        return 1.0 - suma * math.exp(-x + a * math.log(x) - math.lgamma(a))
    tiny = 1e-300
    b = x + 1 - a
    c = 1 / tiny
    d = 1 / b
    h = d
    for i in range(1, 1000):
        an = -i * (i - a)
        b += 2
        d = an * d + b
        d = tiny if abs(d) < tiny else d
        c = b + an / c
        c = tiny if abs(c) < tiny else c
        d = 1 / d
        delta = d * c
        h *= delta
        if abs(delta - 1) < 1e-15:
            break
    return math.exp(-x + a * math.log(x) - math.lgamma(a)) * h


def chi2_sf(x, grados):
    """Función de supervivencia de la chi-cuadrado: P(X >= x)."""
    return _gamma_incompleta_superior_regularizada(grados / 2, x / 2)


def chi_cuadrado_bondad(observados, esperados):
    """(estadístico, grados de libertad, valor p) de la bondad de ajuste. Los esperados deben sumar lo mismo que los observados."""
    if len(observados) != len(esperados) or len(observados) < 2:
        raise ValueError("se necesitan al menos dos categorías con sus esperados")
    if abs(sum(observados) - sum(esperados)) > 1e-6 * max(1, sum(observados)):
        raise ValueError("los esperados deben sumar lo mismo que los observados")
    estadistico = sum((o - e) ** 2 / e for o, e in zip(observados, esperados))
    grados = len(observados) - 1
    return estadistico, grados, chi2_sf(estadistico, grados)


def _rangos_con_empates(valores_absolutos):
    orden = sorted(range(len(valores_absolutos)), key=lambda i: valores_absolutos[i])
    rangos = [0.0] * len(valores_absolutos)
    i = 0
    empates = []
    while i < len(orden):
        j = i
        while j + 1 < len(orden) and valores_absolutos[orden[j + 1]] == valores_absolutos[orden[i]]:
            j += 1
        for k in range(i, j + 1):
            rangos[orden[k]] = (i + j) / 2 + 1
        if j > i:
            empates.append(j - i + 1)
        i = j + 1
    return rangos, empates


def wilcoxon_pareado(diferencias):
    """Prueba de rangos con signo de Wilcoxon sobre diferencias pareadas (bilateral).

    Descarta las diferencias iguales a cero. Con n <= 25 y sin empates el valor p es exacto; en los demás casos usa la
    aproximación normal con corrección por empates y por continuidad. Devuelve W+ (suma de los rangos positivos), W-, el
    número de pares usados, el valor p y el tamaño del efecto r = Z / √n."""
    difs = [d for d in diferencias if d != 0]
    n = len(difs)
    if n == 0:
        return {"n": 0, "w_mas": 0.0, "w_menos": 0.0, "p": 1.0, "r": 0.0, "metodo": "sin diferencias"}
    rangos, empates = _rangos_con_empates([abs(d) for d in difs])
    w_mas = sum(r for r, d in zip(rangos, difs) if d > 0)
    w_menos = sum(r for r, d in zip(rangos, difs) if d < 0)
    total = n * (n + 1) / 2
    media = total / 2
    varianza = n * (n + 1) * (2 * n + 1) / 24 - sum(t ** 3 - t for t in empates) / 48
    if n <= 25 and not empates:
        # Distribución exacta de la suma de rangos: cada rango entra o no entra
        cuentas = [0] * (int(total) + 1)
        cuentas[0] = 1
        for rango in range(1, n + 1):
            for suma in range(int(total), rango - 1, -1):
                cuentas[suma] += cuentas[suma - rango]
        w = int(min(w_mas, w_menos))
        p = min(1.0, 2 * sum(cuentas[: w + 1]) / 2 ** n)
        metodo = "exacta"
    else:
        z = (abs(w_mas - media) - 0.5) / math.sqrt(varianza) if varianza > 0 else 0.0
        p = min(1.0, 2 * (1 - NormalDist().cdf(max(z, 0.0))))
        metodo = "aproximación normal"
    z_efecto = (w_mas - media) / math.sqrt(varianza) if varianza > 0 else 0.0
    return {"n": n, "w_mas": w_mas, "w_menos": w_menos, "p": p, "r": abs(z_efecto) / math.sqrt(n), "metodo": metodo}


def diferencia_minima_detectable(desviacion_de_las_diferencias, n, alpha=0.05, potencia=0.80):
    """Diferencia media mínima que una prueba pareada detectaría con ese n, con la aproximación normal. Para Wilcoxon se
    divide por √0,955 (su eficiencia asintótica frente a la t pareada). Es un cálculo aproximado, no una potencia exacta."""
    if n < 2 or desviacion_de_las_diferencias is None:
        return None
    z = NormalDist().inv_cdf(1 - alpha / 2) + NormalDist().inv_cdf(potencia)
    return z * desviacion_de_las_diferencias / math.sqrt(n) / math.sqrt(0.955)


# ---------------------------------------------------------------------------------------------
# Clasificación: el puntaje frente a un acierto o un error
# ---------------------------------------------------------------------------------------------

def auc(puntajes, etiquetas):
    """Área bajo la curva ROC (probabilidad de que un positivo tenga más puntaje que un negativo; los empates valen 1/2).
    Etiqueta 1 = positivo. None si falta una de las dos clases."""
    positivos = [p for p, e in zip(puntajes, etiquetas) if e == 1]
    negativos = [p for p, e in zip(puntajes, etiquetas) if e == 0]
    if not positivos or not negativos:
        return None
    ganadas = sum((p > q) + 0.5 * (p == q) for p in positivos for q in negativos)
    return ganadas / (len(positivos) * len(negativos))


def brier(probabilidades, etiquetas):
    """Error cuadrático medio entre la probabilidad y el resultado (0 es perfecto; 0,25 es no saber nada con p = 0,5)."""
    if not etiquetas:
        return None
    return sum((p - e) ** 2 for p, e in zip(probabilidades, etiquetas)) / len(etiquetas)


def curva_de_confiabilidad(probabilidades, etiquetas, grupos=10):
    """Agrupa por deciles de la probabilidad y compara el promedio predicho con la proporción observada."""
    pares = sorted(zip(probabilidades, etiquetas))
    n = len(pares)
    filas = []
    for g in range(grupos):
        trozo = pares[g * n // grupos:(g + 1) * n // grupos]
        if not trozo:
            continue
        filas.append({"grupo": g + 1, "n": len(trozo), "predicho": mean(p for p, _ in trozo),
                      "observado": mean(e for _, e in trozo), "minimo": trozo[0][0], "maximo": trozo[-1][0]})
    return filas


def curva_precision_recall(puntajes, etiquetas):
    """Puntos (umbral, precisión, exhaustividad) tomando como positivos los puntajes >= umbral."""
    positivos = sum(etiquetas)
    puntos = []
    for umbral in sorted(set(puntajes), reverse=True):
        tp = sum(1 for p, e in zip(puntajes, etiquetas) if p >= umbral and e == 1)
        fp = sum(1 for p, e in zip(puntajes, etiquetas) if p >= umbral and e == 0)
        puntos.append((umbral, tp / (tp + fp) if tp + fp else None, tp / positivos if positivos else None))
    return puntos


def resumen_numerico(valores):
    """n, media, mediana, mínimo, máximo y desviación de una lista (None donde no se puede calcular)."""
    valores = list(valores)
    return {"n": len(valores), "media": mean(valores) if valores else None, "mediana": median(valores) if valores else None,
            "minimo": min(valores) if valores else None, "maximo": max(valores) if valores else None,
            "desviacion": stdev(valores) if len(valores) > 1 else None}


def poisson_binomial_p(probabilidades, k):
    """Valor p exacto bilateral de observar k éxitos cuando cada ensayo tiene su propia probabilidad (por ejemplo, un trámite
    por cada mes con la proporción esperada de ese mes). Mismo criterio que prueba_binomial: suma las probabilidades menores o
    iguales a la observada. Con probabilidades iguales coincide con la binomial."""
    n = len(probabilidades)
    if not 0 <= k <= n:
        raise ValueError("k debe estar entre 0 y el número de ensayos")
    dist = [1.0] + [0.0] * n
    for i, p in enumerate(probabilidades, 1):
        for j in range(i, 0, -1):
            dist[j] = dist[j] * (1 - p) + dist[j - 1] * p
        dist[0] *= (1 - p)
    observada = dist[k]
    return min(1.0, sum(d for d in dist if d <= observada * (1 + 1e-9)))
