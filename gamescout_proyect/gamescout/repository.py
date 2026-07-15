"""Módulo encargado de la persistencia de datos en la base de datos SQLite.

Define el repositorio que interactúa con las tablas Product y ProductType.
"""

from typing import Any, Dict, List

from sqlalchemy.orm import selectinload
from sqlmodel import Session, select

from gamescout.models import Product, ProductType, engine


class ProductRepository:
    """Repositorio para gestionar las operaciones de base de datos.

    Attributes:
        engine: Motor de conexión a la base de datos.
    """

    def __init__(self) -> None:
        """Inicializa el repositorio conectándose al motor de SQLite."""
        self.engine = engine

    def get_or_create_type(self, session: Session, name: str) -> ProductType:
        """Busca un ProductType por su nombre; si no existe, lo crea usando la sesión actual.

        Args:
            session (Session): La sesión activa de base de datos.
            name (str): Nombre de la categoría (ej. 'Action').

        Returns:
            ProductType: La entidad guardada o recuperada de la base de datos.
        """
        statement = select(ProductType).where(ProductType.name == name)
        db_type = session.exec(statement).first()

        if not db_type:
            db_type = ProductType(name=name)
            session.add(db_type)
            session.flush()  # Envía los datos a SQLite para obtener el ID sin cerrar la transacción
            session.refresh(db_type)

        return db_type

    def upsert_products(self, products_data: List[Dict[str, Any]]) -> None:
        """Inserta o actualiza una lista de productos evitando duplicados."""
        with Session(self.engine) as session:
            for data in products_data:
                # Le pasamos la 'session' abierta al método interno
                type_obj = self.get_or_create_type(session, data["type_name"])
                type_id = type_obj.id

                stmt_prod = select(Product).where(Product.product_id == data["product_id"])
                db_prod = session.exec(stmt_prod).first()

                if db_prod:
                    db_prod.title = data["title"]
                    db_prod.price_eur = data["price_eur"]
                    db_prod.type_id = type_id
                    session.add(db_prod)
                else:
                    new_prod = Product(
                        product_id=data["product_id"],
                        title=data["title"],
                        price_eur=data["price_eur"],
                        type_id=type_id,
                    )
                    session.add(new_prod)

            # Un único commit al final para guardar todo de forma segura
            session.commit()

    def get_top_n(self, n: int) -> List[Product]:
        """Obtiene los N productos más caros de la base de datos.

        Args:
            n (int): Cantidad de productos a recuperar.

        Returns:
            List[Product]: Lista de productos más caros. La relación 'type'
            queda disponible para usarse fuera de la sesión.
        """
        with Session(self.engine) as session:
            # selectinload permite usar p.type.name después de cerrada la sesión
            statement = (
                select(Product)
                .options(selectinload(Product.type))  # type: ignore
                .order_by(Product.price_eur.desc())  # type: ignore
                .limit(n)
            )
            return list(session.exec(statement).all())

    def get_products_by_type(self, type_name: str) -> List[Product]:
        """Obtiene todos los productos asociados a una categoría específica.

        Args:
            type_name (str): Nombre de la categoría (ej. 'Action').

        Returns:
            List[Product]: Lista de productos que pertenecen al tipo dado.
        """
        with Session(self.engine) as session:
            statement = (
                select(Product)
                .join(ProductType)
                .where(ProductType.name == type_name)
                .options(selectinload(Product.type))  # type: ignore
            )
            return list(session.exec(statement).all())
