"""Módulo que define los modelos de base de datos y validación usando SQLModel.

Incluye la definición de las tablas ProductType y Product, junto con la
configuración de la base de datos SQLite.
"""

from datetime import datetime
from typing import List, Optional

from sqlmodel import Field, Relationship, SQLModel, create_engine

# Configuración del motor de base de datos SQLite
SQLITE_FILE_NAME = "data/gamescout.db"
SQLITE_URL = f"sqlite:///{SQLITE_FILE_NAME}"

# echo=True permite ver las sentencias SQL generadas en consola (útil en desarrollo)
engine = create_engine(SQLITE_URL, echo=False)


class ProductType(SQLModel, table=True):
    """Modelo que representa la tabla de categorías o tipos de producto.

    Attributes:
        id (Optional[int]): Identificador único autogenerado por la base de datos.
        name (str): Nombre del tipo de producto (ej. 'Action', 'RPG').
            Debe ser único y no estar vacío.
        products (List['Product']): Relación bidireccional hacia los productos
            que pertenecen a este tipo.
    """

    id: Optional[int] = Field(default=None, primary_key=True)
    # Validaciones: min_length=1 asegura que el string no esté vacío
    name: str = Field(unique=True, index=True, min_length=1)

    # Relación: un tipo de producto tiene muchos productos
    products: List["Product"] = Relationship(back_populates="type")


class Product(SQLModel, table=True):
    """Modelo que representa la tabla de productos extraídos (videojuegos).

    Attributes:
        id (Optional[int]): Identificador único en nuestra base de datos.
        product_id (int): ID original del producto extraído de la URL. Debe ser >= 1.
        title (str): Título del videojuego. No puede estar vacío.
        price_eur (float): Precio en euros. Debe ser >= 0.
        scraped_at (datetime): Fecha y hora en que se extrajo el dato.
        type_id (Optional[int]): Llave foránea hacia ProductType.
        type (Optional[ProductType]): Relación bidireccional para acceder al tipo de producto.
    """

    id: Optional[int] = Field(default=None, primary_key=True)

    # Validaciones: ge=1 (greater or equal to 1)
    product_id: int = Field(ge=1)

    # Validaciones: min_length=1 asegura que no esté vacío
    title: str = Field(min_length=1)

    # Validaciones: ge=0 asegura que no haya precios negativos
    price_eur: float = Field(ge=0.0)

    scraped_at: datetime = Field(default_factory=datetime.now)

    # Llave foránea refiriendo a la tabla generada por ProductType (en minúsculas)
    type_id: Optional[int] = Field(default=None, foreign_key="producttype.id")

    # Relación: cada producto pertenece a un único tipo de producto
    type: Optional[ProductType] = Relationship(back_populates="products")


def create_db_and_tables() -> None:
    """Crea la base de datos y todas las tablas definidas si no existen.

    Esta función lee la metadata de SQLModel y genera la estructura en SQLite
    basada en las clases que heredan de SQLModel (ProductType y Product).

    Args:
        Ninguno.

    Returns:
        None
    """
    SQLModel.metadata.create_all(engine)


if __name__ == "__main__":
    # Script de prueba rápida para generar la base de datos
    create_db_and_tables()
    print(f"Base de datos {SQLITE_FILE_NAME} y tablas creadas exitosamente.")
