"""Módulo encargado de la extracción de datos usando Selenium.

Este módulo navega por el sandbox de Oxylabs, extrae información de los
productos usando XPaths específicos y limpia los datos.
"""

import logging
from typing import Any, Dict, List

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

# Configuración básica de logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class GameScraper:
    """Clase para extraer información de videojuegos mediante Selenium.

    Attributes:
        base_url (str): La URL base del sitio web a scrapear.
        timeout (int): Tiempo máximo en segundos para las esperas explícitas.
    """

    def __init__(
        self, base_url: str = "https://sandbox.oxylabs.io/products", timeout: int = 10
    ) -> None:
        """Inicializa el scraper con una URL base y un timeout.

        Args:
            base_url (str, optional): La URL base. Por defecto usa el sandbox de Oxylabs.
            timeout (int, optional): Segundos de espera máxima. Por defecto es 10.
        """
        self.base_url = base_url
        self.timeout = timeout

    def _get_driver(self) -> webdriver.Chrome:
        """Configura y retorna una instancia de Chrome WebDriver en modo headless.

        Returns:
            webdriver.Chrome: Instancia configurada del navegador.
        """
        options = Options()
        options.add_argument("--headless")
        options.add_argument("--disable-gpu")
        options.add_argument("--no-sandbox")
        options.add_argument("--window-size=1920,1080")

        return webdriver.Chrome(options=options)

    def _clean_price(self, raw_price: str) -> float:
        """Limpia el texto del precio y lo convierte a formato numérico.

        Elimina el símbolo de euro y espacios, reemplaza comas por puntos
        y convierte el resultado final a float.

        Args:
            raw_price (str): El texto del precio extraído (ej. "29,99 €").

        Returns:
            float: El precio en formato numérico (ej. 29.99).
        """
        clean_str = raw_price.replace("€", "").replace(" ", "").replace(",", ".")
        return float(clean_str)

    def _extract_product_id(self, url: str) -> int:
        """Extrae el ID del producto desde su URL.

        Args:
            url (str): La URL del producto.

        Returns:
            int: El ID numérico del producto extraído de la URL.
        """
        parts = url.rstrip("/").split("/")
        return int(parts[-1])

    def fetch_games(self, max_pages: int = 5) -> List[Dict[str, Any]]:
        """Recorre las páginas de productos y extrae sus datos usando XPaths.

        Utiliza esperas explícitas para aguardar por las tarjetas de producto y
        maneja los errores individualmente. Si una tarjeta tiene varias categorías,
        extrae solo la primera según lo solicitado.

        Args:
            max_pages (int, optional): Número máximo de páginas a recorrer.
                Por defecto es 5.

        Returns:
            List[Dict[str, Any]]: Lista de diccionarios con los datos limpios.
        """
        driver = self._get_driver()
        scraped_data: List[Dict[str, Any]] = []

        # XPath que engloba TODAS las tarjetas de la grilla (sin el div[1] final)
        grid_xpath = '//*[@id="__next"]/main/div/div/div/div[2]/div/div'

        try:
            for page in range(1, max_pages + 1):
                url = f"{self.base_url}?page={page}"
                logger.info(f"Navegando a la página {page}: {url}")
                driver.get(url)

                try:
                    wait = WebDriverWait(driver, self.timeout)
                    cards = wait.until(EC.presence_of_all_elements_located((By.XPATH, grid_xpath)))
                except Exception as e:
                    logger.warning(f"No se encontraron tarjetas en la página {page}. Error: {e}")
                    continue

                for idx, card in enumerate(cards):
                    try:
                        # Se usan XPaths relativos (comienzan con ./) buscando dentro de 'card'
                        link_el = card.find_element(By.XPATH, "./a[1]")
                        product_url = link_el.get_attribute("href")

                        if not product_url:
                            raise ValueError("URL no encontrada en la tarjeta.")

                        product_id = self._extract_product_id(product_url)

                        title = card.find_element(By.XPATH, "./a[1]/h4").text.strip()

                        raw_type_name = card.find_element(By.XPATH, "./p[1]").text.strip()
                        # Dividimos por saltos de línea y tomamos solo el primer elemento
                        type_name = raw_type_name.split("\n")[0].strip()

                        raw_price = card.find_element(By.XPATH, "./div[3]").text.strip()
                        price_eur = self._clean_price(raw_price)

                        scraped_data.append(
                            {
                                "product_id": product_id,
                                "title": title,
                                "type_name": type_name,
                                "price_eur": price_eur,
                            }
                        )

                    except Exception as e:
                        logger.warning(
                            f"Error extrayendo la tarjeta {idx} de la página {page}: {e}"
                        )
                        continue

        finally:
            logger.info("Cerrando el navegador Selenium.")
            driver.quit()

        return scraped_data
