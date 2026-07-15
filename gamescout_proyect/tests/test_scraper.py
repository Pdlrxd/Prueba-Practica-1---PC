"""Módulo de pruebas unitarias para el scraper de Selenium.

Utiliza mocks para simular el comportamiento del navegador y evaluar
la lógica interna sin depender de la red ni de tiempos de carga reales.
"""

from typing import Any
from unittest.mock import MagicMock, patch

import pytest

from gamescout.scraper import GameScraper


@pytest.fixture
def scraper() -> GameScraper:
    """Fixture que provee una instancia fresca de GameScraper.

    Returns:
        GameScraper: Instancia configurada por defecto.
    """
    return GameScraper()


def test_clean_price(scraper: GameScraper) -> None:
    """Prueba la correcta limpieza y conversión del texto del precio.

    Args:
        scraper (GameScraper): Fixture de la clase GameScraper.
    """
    assert scraper._clean_price("29,99 €") == 29.99
    assert scraper._clean_price(" 15,50€ ") == 15.50
    assert scraper._clean_price("0,00 €") == 0.0
    assert scraper._clean_price("1000,99") == 1000.99


def test_extract_product_id(scraper: GameScraper) -> None:
    """Prueba la extracción correcta del ID del producto desde su URL.

    Args:
        scraper (GameScraper): Fixture de la clase GameScraper.
    """
    url_1 = "https://sandbox.oxylabs.io/products/12"
    url_2 = "https://sandbox.oxylabs.io/products/45/"

    assert scraper._extract_product_id(url_1) == 12
    assert scraper._extract_product_id(url_2) == 45


@patch("gamescout.scraper.WebDriverWait")
@patch.object(GameScraper, "_get_driver")
def test_fetch_games(
    mock_get_driver: MagicMock, mock_webdriver_wait: MagicMock, scraper: GameScraper
) -> None:
    """Prueba el flujo principal de extracción simulando las tarjetas HTML.

    Args:
        mock_get_driver (MagicMock): Mock del método que instancia Chrome.
        mock_webdriver_wait (MagicMock): Mock de la espera explícita.
        scraper (GameScraper): Fixture de la clase GameScraper.
    """
    mock_driver = MagicMock()
    mock_get_driver.return_value = mock_driver

    mock_card_1 = MagicMock()
    mock_card_2 = MagicMock()

    link_el = MagicMock()
    link_el.get_attribute.return_value = "https://sandbox/products/1"

    title_el = MagicMock()
    title_el.text = "Juego de Prueba"

    type_el = MagicMock()
    type_el.text = "RPG"

    price_el = MagicMock()
    price_el.text = "59,99 €"

    def card_find_element_side_effect(by: Any, value: str) -> MagicMock:
        if "./a[1]" in value and "h4" not in value:
            return link_el
        if "./a[1]/h4" in value:
            return title_el
        if "./p[1]" in value:
            return type_el
        if "./div[3]" in value:
            return price_el
        return MagicMock()

    mock_card_1.find_element.side_effect = card_find_element_side_effect
    mock_card_2.find_element.side_effect = Exception("Elemento no encontrado")

    mock_wait_instance = MagicMock()
    mock_wait_instance.until.return_value = [mock_card_1, mock_card_2]
    mock_webdriver_wait.return_value = mock_wait_instance

    results = scraper.fetch_games(max_pages=1)

    assert len(results) == 1
    assert results[0]["product_id"] == 1
    assert results[0]["title"] == "Juego de Prueba"
    assert results[0]["type_name"] == "RPG"
    assert results[0]["price_eur"] == 59.99

    mock_driver.quit.assert_called_once()
