"""Módulo de pruebas unitarias para los cálculos estadísticos de Numba."""

import numpy as np
from numpy.testing import assert_array_equal, assert_allclose

from app.stats import category_stats, price_zscores, price_zscores_python


def test_category_stats() -> None:
    """Verifica el cálculo de estadísticas por categoría (Numba)."""
    # Preparación de datos (Setup)
    prices = np.array([10.0, 20.0, 30.0, 40.0, 50.0], dtype=np.float64)
    # Categoría 1 tiene precios [10, 20] y Categoría 2 tiene [30, 40, 50]
    type_ids = np.array([1, 1, 2, 2, 2], dtype=np.int64)

    # Ejecución (Act)
    out_ids, counts, mins, maxs, means, stds = category_stats(prices, type_ids)

    # Verificación (Assert)
    assert_array_equal(out_ids, np.array([1, 2]))
    assert_array_equal(counts, np.array([2, 3]))
    assert_array_equal(mins, np.array([10.0, 30.0]))
    assert_array_equal(maxs, np.array([20.0, 50.0]))
    assert_allclose(means, np.array([15.0, 40.0]))
    # Std pop cat 1: sqrt(((10-15)^2 + (20-15)^2)/2) = 5.0
    # Std pop cat 2: sqrt(((30-40)^2 + 0 + (50-40)^2)/3) = 8.1649658
    assert_allclose(stds, np.array([5.0, 8.1649658]), rtol=1e-5)


def test_price_zscores_numba() -> None:
    """Verifica que el z-score por categoría se calcule correctamente."""
    prices = np.array([10.0, 20.0, 30.0, 40.0, 50.0], dtype=np.float64)
    type_ids = np.array([1, 1, 2, 2, 2], dtype=np.int64)

    zscores = price_zscores(prices, type_ids)

    # Cat 1: mean=15, std=5. Z-scores: (10-15)/5 = -1, (20-15)/5 = 1
    # Cat 2: mean=40, std=8.165. Z-scores: (30-40)/8.165 = -1.2247, 0, 1.2247
    expected = np.array([-1.0, 1.0, -1.22474487, 0.0, 1.22474487])
    assert_allclose(zscores, expected, rtol=1e-5)


def test_python_vs_numba_zscores() -> None:
    """Asegura que la versión de Python puro y Numba retornen lo mismo."""
    prices = np.array([15.5, 22.1, 8.9, 44.0, 12.0, 15.5], dtype=np.float64)
    type_ids = np.array([1, 1, 1, 2, 2, 3], dtype=np.int64)

    z_numba = price_zscores(prices, type_ids)
    z_python = price_zscores_python(prices, type_ids)

    # Ambas implementaciones deben ser matemáticamente idénticas
    assert_allclose(z_numba, z_python, rtol=1e-5)


def test_empty_arrays() -> None:
    """Verifica el comportamiento de las funciones ante arreglos vacíos."""
    empty_prices = np.empty(0, dtype=np.float64)
    empty_types = np.empty(0, dtype=np.int64)

    # Probar category_stats
    out_ids, counts, mins, maxs, means, stds = category_stats(empty_prices, empty_types)
    assert len(out_ids) == 0
    assert len(counts) == 0

    # Probar z-scores
    zscores = price_zscores(empty_prices, empty_types)
    assert len(zscores) == 0
