"""
Repositorio SQLAlchemy para productos.

Este modulo contiene la implementacion concreta del contrato de productos
utilizando modelos ORM y una sesion de SQLAlchemy.
"""

from sqlalchemy.orm import Session

from src.domain.entities import Product
from src.domain.repositories import IProductRepository
from src.infrastructure.db.models import ProductModel


class SQLProductRepository(IProductRepository):
    """
    Implementacion SQL del repositorio de productos.

    Attributes:
        db (Session): Sesion activa de SQLAlchemy.
    """

    def __init__(self, db: Session) -> None:
        """
        Inicializa el repositorio con una sesion de base de datos.

        Args:
            db (Session): Sesion de SQLAlchemy inyectada.
        """
        self.db = db

    def get_all(self) -> list[Product]:
        """
        Obtiene todos los productos persistidos.

        Returns:
            list[Product]: Lista de entidades de dominio.
        """
        models = self.db.query(ProductModel).all()
        return [self._model_to_entity(model) for model in models]

    def get_by_id(self, product_id: int) -> Product | None:
        """
        Busca un producto por ID.

        Args:
            product_id (int): Identificador del producto.

        Returns:
            Product | None: Entidad encontrada o `None`.
        """
        model = self.db.query(ProductModel).filter(ProductModel.id == product_id).first()
        if model is None:
            return None
        return self._model_to_entity(model)

    def get_by_brand(self, brand: str) -> list[Product]:
        """
        Obtiene productos filtrados por marca.

        Args:
            brand (str): Marca a consultar.

        Returns:
            list[Product]: Lista de productos de esa marca.
        """
        models = self.db.query(ProductModel).filter(ProductModel.brand == brand).all()
        return [self._model_to_entity(model) for model in models]

    def get_by_category(self, category: str) -> list[Product]:
        """
        Obtiene productos filtrados por categoria.

        Args:
            category (str): Categoria a consultar.

        Returns:
            list[Product]: Lista de productos de esa categoria.
        """
        models = (
            self.db.query(ProductModel).filter(ProductModel.category == category).all()
        )
        return [self._model_to_entity(model) for model in models]

    def save(self, product: Product) -> Product:
        """
        Guarda o actualiza un producto.

        Args:
            product (Product): Entidad a persistir.

        Returns:
            Product: Entidad persistida con informacion actualizada.
        """
        if product.id is None:
            model = self._entity_to_model(product)
            self.db.add(model)
        else:
            model = (
                self.db.query(ProductModel).filter(ProductModel.id == product.id).first()
            )
            if model is None:
                model = self._entity_to_model(product)
                self.db.add(model)
            else:
                model.name = product.name
                model.brand = product.brand
                model.category = product.category
                model.size = product.size
                model.color = product.color
                model.price = product.price
                model.stock = product.stock
                model.description = product.description

        self.db.commit()
        self.db.refresh(model)
        return self._model_to_entity(model)

    def delete(self, product_id: int) -> bool:
        """
        Elimina un producto por su ID.

        Args:
            product_id (int): Identificador del producto.

        Returns:
            bool: `True` si se elimino el producto, `False` si no existia.
        """
        model = self.db.query(ProductModel).filter(ProductModel.id == product_id).first()
        if model is None:
            return False

        self.db.delete(model)
        self.db.commit()
        return True

    def _model_to_entity(self, model: ProductModel) -> Product:
        """
        Convierte un modelo ORM en una entidad del dominio.

        Args:
            model (ProductModel): Modelo ORM de producto.

        Returns:
            Product: Entidad del dominio equivalente.
        """
        return Product(
            id=model.id,
            name=model.name,
            brand=model.brand,
            category=model.category,
            size=model.size,
            color=model.color,
            price=model.price,
            stock=model.stock,
            description=model.description,
        )

    def _entity_to_model(self, entity: Product) -> ProductModel:
        """
        Convierte una entidad del dominio en un modelo ORM.

        Args:
            entity (Product): Entidad a convertir.

        Returns:
            ProductModel: Modelo ORM equivalente.
        """
        return ProductModel(
            id=entity.id,
            name=entity.name,
            brand=entity.brand,
            category=entity.category,
            size=entity.size,
            color=entity.color,
            price=entity.price,
            stock=entity.stock,
            description=entity.description,
        )
