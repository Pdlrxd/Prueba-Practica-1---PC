"""Punto de entrada principal de la aplicación GameScraper.

Orquesta la inicialización de la base de datos, el proceso de extracción
con Selenium y el guardado/consulta de datos a través del repositorio.
"""

import logging

from gamescout.models import create_db_and_tables
from gamescout.repository import ProductRepository
from gamescout.scraper import GameScraper

# Configuración básica para ver la ejecución en consola
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)


def main() -> None:
    """Ejecuta el flujo completo del proyecto.

    Crea las tablas, extrae datos (limitado a 2 páginas para agilidad),
    los guarda usando upsert y demuestra consultas requeridas.
    """
    logger.info("1. Inicializando base de datos SQLite...")
    create_db_and_tables()

    logger.info("2. Iniciando scraping con Selenium (5 páginas)...")
    scraper = GameScraper()
    # Recorremos las primeras 5 páginas según el requerimiento
    scraped_data = scraper.fetch_games(max_pages=5)

    if not scraped_data:
        logger.warning("No se extrajeron datos. Revisa la red o los XPaths.")
        return

    logger.info(f"Se extrajeron {len(scraped_data)} productos.")

    logger.info("3. Guardando datos en SQLite (Upserting)...")
    repo = ProductRepository()
    repo.upsert_products(scraped_data)

    logger.info("4. Consultando los 5 juegos más caros (Top N):")
    top_5 = repo.get_top_n(n=5)
    for prod in top_5:
        # Navegamos la relación bidireccional gracias a SQLModel de forma limpia
        tipo = prod.type.name if prod.type else "Sin Categoría"
        print(f"   -> {prod.title} | Tipo: {tipo} | Precio: {prod.price_eur}€")

    # Escogemos "Action" como ejemplo; puede cambiarse según la web
    target_type = "Action"
    logger.info(f"5. Consultando todos los juegos de tipo '{target_type}':")
    action_games = repo.get_products_by_type(target_type)

    if action_games:
        for game in action_games:
            print(f"   -> {game.title} - {game.price_eur}€")
    else:
        print(f"   -> No hay juegos registrados con el tipo '{target_type}'.")

    logger.info("¡Proceso finalizado con éxito!")


if __name__ == "__main__":
    main()
