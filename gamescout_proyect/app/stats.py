"""Módulo de cálculos numéricos acelerados con Numba."""

import numpy as np
from numba import njit


@njit
def category_stats(
    prices: np.ndarray, type_ids: np.ndarray
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """
    Calcula estadísticas (cantidad, min, max, media, desviación estándar) por categoría.
    Implementación iterativa acelerada con Numba.

    Parameters
    ----------
    prices : np.ndarray
        Arreglo 1D de NumPy con los precios (float64).
    type_ids : np.ndarray
        Arreglo 1D de NumPy con los IDs de categoría (int64) alineado con los precios.

    Returns
    -------
    tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]
        Tupla con 6 arreglos 1D correspondientes a los tipos presentes:
        (ids, counts, mins, maxs, means, stds).
    """
    if len(prices) == 0:
        arr_i = np.empty(0, dtype=np.int64)
        arr_f = np.empty(0, dtype=np.float64)
        return arr_i, arr_i, arr_f, arr_f, arr_f, arr_f

    # Encontrar el type_id máximo manualmente
    max_id = 0
    for i in range(len(type_ids)):
        if type_ids[i] > max_id:
            max_id = type_ids[i]

    # Inicializar arreglos acumuladores
    counts = np.zeros(max_id + 1, dtype=np.int64)
    mins = np.full(max_id + 1, np.inf, dtype=np.float64)
    maxs = np.full(max_id + 1, -np.inf, dtype=np.float64)
    sums = np.zeros(max_id + 1, dtype=np.float64)

    # Primer recorrido: acumuladores básicos
    for i in range(len(prices)):
        tid = type_ids[i]
        p = prices[i]
        counts[tid] += 1
        sums[tid] += p
        if p < mins[tid]:
            mins[tid] = p
        if p > maxs[tid]:
            maxs[tid] = p

    # Cálculo de medias
    means = np.zeros(max_id + 1, dtype=np.float64)
    for tid in range(max_id + 1):
        if counts[tid] > 0:
            means[tid] = sums[tid] / counts[tid]

    # Segundo recorrido: sumatoria de diferencias al cuadrado para desviación
    sum_sq = np.zeros(max_id + 1, dtype=np.float64)
    for i in range(len(prices)):
        tid = type_ids[i]
        sum_sq[tid] += (prices[i] - means[tid]) ** 2

    stds = np.zeros(max_id + 1, dtype=np.float64)
    for tid in range(max_id + 1):
        if counts[tid] > 0:
            stds[tid] = (sum_sq[tid] / counts[tid]) ** 0.5

    # Filtrar solo las categorías que tienen elementos presentes
    num_present = 0
    for tid in range(max_id + 1):
        if counts[tid] > 0:
            num_present += 1

    out_ids = np.zeros(num_present, dtype=np.int64)
    out_counts = np.zeros(num_present, dtype=np.int64)
    out_mins = np.zeros(num_present, dtype=np.float64)
    out_maxs = np.zeros(num_present, dtype=np.float64)
    out_means = np.zeros(num_present, dtype=np.float64)
    out_stds = np.zeros(num_present, dtype=np.float64)

    idx = 0
    for tid in range(max_id + 1):
        if counts[tid] > 0:
            out_ids[idx] = tid
            out_counts[idx] = counts[tid]
            out_mins[idx] = mins[tid]
            out_maxs[idx] = maxs[tid]
            out_means[idx] = means[tid]
            out_stds[idx] = stds[tid]
            idx += 1

    return out_ids, out_counts, out_mins, out_maxs, out_means, out_stds


@njit
def price_zscores(prices: np.ndarray, type_ids: np.ndarray) -> np.ndarray:
    """
    Calcula el z-score de cada precio respecto al promedio y desviación estándar
    de su propia categoría (versión acelerada con Numba).

    Parameters
    ----------
    prices : np.ndarray
        Arreglo de precios.
    type_ids : np.ndarray
        Arreglo de IDs de categoría de cada producto.

    Returns
    -------
    np.ndarray
        Arreglo de z-scores del mismo tamaño que prices.
    """
    if len(prices) == 0:
        return np.empty(0, dtype=np.float64)

    max_id = 0
    for i in range(len(type_ids)):
        if type_ids[i] > max_id:
            max_id = type_ids[i]

    counts = np.zeros(max_id + 1, dtype=np.int64)
    sums = np.zeros(max_id + 1, dtype=np.float64)

    for i in range(len(prices)):
        tid = type_ids[i]
        counts[tid] += 1
        sums[tid] += prices[i]

    means = np.zeros(max_id + 1, dtype=np.float64)
    for tid in range(max_id + 1):
        if counts[tid] > 0:
            means[tid] = sums[tid] / counts[tid]

    sum_sq = np.zeros(max_id + 1, dtype=np.float64)
    for i in range(len(prices)):
        tid = type_ids[i]
        sum_sq[tid] += (prices[i] - means[tid]) ** 2

    stds = np.zeros(max_id + 1, dtype=np.float64)
    for tid in range(max_id + 1):
        if counts[tid] > 0:
            stds[tid] = (sum_sq[tid] / counts[tid]) ** 0.5

    # Calcular los z-scores iterando una última vez
    zscores = np.zeros(len(prices), dtype=np.float64)
    for i in range(len(prices)):
        tid = type_ids[i]
        if stds[tid] > 0:
            zscores[i] = (prices[i] - means[tid]) / stds[tid]
        else:
            zscores[i] = 0.0

    return zscores


def price_zscores_python(prices: np.ndarray, type_ids: np.ndarray) -> np.ndarray:
    """
    Calcula el z-score de cada precio respecto al promedio de su categoría.
    VERSIÓN EN PYTHON PURO (sin Numba) empleada exclusivamente para benchmarks.

    Parameters
    ----------
    prices : np.ndarray
        Arreglo de precios.
    type_ids : np.ndarray
        Arreglo de IDs de categoría de cada producto.

    Returns
    -------
    np.ndarray
        Arreglo de z-scores del mismo tamaño que prices.
    """
    if len(prices) == 0:
        return np.empty(0, dtype=np.float64)

    max_id = 0
    for i in range(len(type_ids)):
        if type_ids[i] > max_id:
            max_id = type_ids[i]

    counts = np.zeros(max_id + 1, dtype=np.int64)
    sums = np.zeros(max_id + 1, dtype=np.float64)

    for i in range(len(prices)):
        tid = type_ids[i]
        counts[tid] += 1
        sums[tid] += prices[i]

    means = np.zeros(max_id + 1, dtype=np.float64)
    for tid in range(max_id + 1):
        if counts[tid] > 0:
            means[tid] = sums[tid] / counts[tid]

    sum_sq = np.zeros(max_id + 1, dtype=np.float64)
    for i in range(len(prices)):
        tid = type_ids[i]
        sum_sq[tid] += (prices[i] - means[tid]) ** 2

    stds = np.zeros(max_id + 1, dtype=np.float64)
    for tid in range(max_id + 1):
        if counts[tid] > 0:
            stds[tid] = (sum_sq[tid] / counts[tid]) ** 0.5

    zscores = np.zeros(len(prices), dtype=np.float64)
    for i in range(len(prices)):
        tid = type_ids[i]
        if stds[tid] > 0:
            zscores[i] = (prices[i] - means[tid]) / stds[tid]
        else:
            zscores[i] = 0.0

    return zscores
