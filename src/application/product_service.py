"""
Servicios de aplicacion relacionados con productos.

Este modulo contiene la capa de orquestacion para los casos de uso de
productos. Se encarga de coordinar repositorios del dominio, validaciones y
conversion entre entidades y DTOs.
"""

from typing import Any, Dict, List

from src.application.dtos import ProductDTO
from src.domain.entities import Product
from src.domain.exceptions import InvalidProductDataError, ProductNotFoundError
from src.domain.repositories import IProductRepository


class ProductService:
    """
    Servicio de aplicacion para gestionar productos.

    Este servicio encapsula los casos de uso relacionados con consulta,
    busqueda, creacion, actualizacion y eliminacion de productos. Tambien
    convierte entidades del dominio a DTOs para exponerlas hacia otras capas.

    Attributes:
        product_repository (IProductRepository): Repositorio inyectado para
            acceder a productos.
    """

    def __init__(self, product_repository: IProductRepository) -> None:
        """
        Inicializa el servicio de productos.

        Args:
            product_repository (IProductRepository): Repositorio de productos
                inyectado por dependencia.
        """
        self.product_repository = product_repository

    def get_all_products(self) -> List[ProductDTO]:
        """
        Obtiene todos los productos del catalogo.

        Returns:
            List[ProductDTO]: Lista completa de productos disponibles en el
            repositorio.
        """
        products = self.product_repository.get_all()
        return [self._to_dto(product) for product in products]

    def get_product_by_id(self, product_id: int) -> ProductDTO:
        """
        Busca un producto por su identificador.

        Args:
            product_id (int): Identificador unico del producto.

        Returns:
            ProductDTO: Producto encontrado convertido a DTO.

        Raises:
            ProductNotFoundError: Si no existe un producto con ese ID.
        """
        product = self.product_repository.get_by_id(product_id)
        if product is None:
            raise ProductNotFoundError(product_id)
        return self._to_dto(product)

    def search_products(self, filters: Dict[str, Any]) -> List[ProductDTO]:
        """
        Filtra productos segun un conjunto de criterios.

        Los filtros se aplican en memoria a partir de la lista completa
        retornada por el repositorio.

        Args:
            filters (Dict[str, Any]): Diccionario de criterios de busqueda,
                como marca, categoria, talla, color o rango de precios.

        Returns:
            List[ProductDTO]: Lista de productos que cumplen los filtros.
        """
        products = self.product_repository.get_all()

        brand = filters.get("brand")
        if brand:
            products = [
                product
                for product in products
                if product.brand.strip().lower() == str(brand).strip().lower()
            ]

        category = filters.get("category")
        if category:
            products = [
                product
                for product in products
                if product.category.strip().lower() == str(category).strip().lower()
            ]

        size = filters.get("size")
        if size:
            products = [
                product
                for product in products
                if product.size.strip().lower() == str(size).strip().lower()
            ]

        color = filters.get("color")
        if color:
            products = [
                product
                for product in products
                if product.color.strip().lower() == str(color).strip().lower()
            ]

        min_price = filters.get("min_price")
        if min_price is not None:
            products = [product for product in products if product.price >= min_price]

        max_price = filters.get("max_price")
        if max_price is not None:
            products = [product for product in products if product.price <= max_price]

        available_only = filters.get("available_only")
        if available_only:
            products = [product for product in products if product.is_available()]

        return [self._to_dto(product) for product in products]

    def create_product(self, product_dto: ProductDTO) -> ProductDTO:
        """
        Crea un nuevo producto a partir de un DTO.

        Args:
            product_dto (ProductDTO): Datos del producto a crear.

        Returns:
            ProductDTO: Producto guardado con su identificador asignado.

        Raises:
            InvalidProductDataError: Si los datos no son validos al construir
                la entidad de dominio.
        """
        product = self._to_entity(product_dto, product_id=None)
        saved_product = self.product_repository.save(product)
        return self._to_dto(saved_product)

    def update_product(self, product_id: int, product_dto: ProductDTO) -> ProductDTO:
        """
        Actualiza un producto existente.

        Args:
            product_id (int): Identificador del producto a actualizar.
            product_dto (ProductDTO): Datos nuevos del producto.

        Returns:
            ProductDTO: Producto actualizado convertido a DTO.

        Raises:
            ProductNotFoundError: Si el producto no existe.
            InvalidProductDataError: Si la entidad resultante es invalida.
        """
        existing_product = self.product_repository.get_by_id(product_id)
        if existing_product is None:
            raise ProductNotFoundError(product_id)

        product = self._to_entity(product_dto, product_id=product_id)
        saved_product = self.product_repository.save(product)
        return self._to_dto(saved_product)

    def delete_product(self, product_id: int) -> bool:
        """
        Elimina un producto por su identificador.

        Args:
            product_id (int): Identificador del producto a eliminar.

        Returns:
            bool: `True` si el producto fue eliminado.

        Raises:
            ProductNotFoundError: Si el producto no existe.
        """
        existing_product = self.product_repository.get_by_id(product_id)
        if existing_product is None:
            raise ProductNotFoundError(product_id)
        return self.product_repository.delete(product_id)

    def get_available_products(self) -> List[ProductDTO]:
        """
        Obtiene unicamente productos con stock disponible.

        Returns:
            List[ProductDTO]: Lista de productos cuyo stock es mayor a cero.
        """
        products = self.product_repository.get_all()
        available_products = [product for product in products if product.is_available()]
        return [self._to_dto(product) for product in available_products]

    def _to_dto(self, product: Product) -> ProductDTO:
        """
        Convierte una entidad de producto a DTO.

        Args:
            product (Product): Entidad de dominio a convertir.

        Returns:
            ProductDTO: DTO equivalente al producto recibido.
        """
        return ProductDTO.model_validate(product)

    def _to_entity(self, product_dto: ProductDTO, product_id: int | None) -> Product:
        """
        Convierte un DTO de producto en una entidad del dominio.

        Args:
            product_dto (ProductDTO): Datos de entrada del producto.
            product_id (int | None): ID que debe asignarse a la entidad.

        Returns:
            Product: Entidad de dominio construida a partir del DTO.

        Raises:
            InvalidProductDataError: Si la entidad resultante no supera las
                validaciones del dominio.
        """
        try:
            return Product(
                id=product_id,
                name=product_dto.name,
                brand=product_dto.brand,
                category=product_dto.category,
                size=product_dto.size,
                color=product_dto.color,
                price=product_dto.price,
                stock=product_dto.stock,
                description=product_dto.description,
            )
        except ValueError as error:
            raise InvalidProductDataError(str(error)) from error
