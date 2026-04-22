"""
Contratos abstractos del dominio para acceso a datos.

Este modulo define las interfaces que deben cumplir las implementaciones de
repositorios en infraestructura para mantener desacoplada la logica de negocio.
"""

from abc import ABC, abstractmethod
from typing import List, Optional

from .entities import ChatMessage, Product


class IProductRepository(ABC):
    """
    Interface que define el contrato para acceder a productos.

    Las implementaciones concretas viven en infraestructura y pueden usar
    SQL, archivos u otros mecanismos de persistencia.
    """

    @abstractmethod
    def get_all(self) -> List[Product]:
        """
        Obtiene todos los productos disponibles.

        Returns:
            List[Product]: Lista completa de productos.
        """
        pass

    @abstractmethod
    def get_by_id(self, product_id: int) -> Optional[Product]:
        """
        Busca un producto por su identificador.

        Args:
            product_id (int): Identificador del producto.

        Returns:
            Optional[Product]: Producto encontrado o `None`.
        """
        pass

    @abstractmethod
    def get_by_brand(self, brand: str) -> List[Product]:
        """
        Obtiene productos de una marca especifica.

        Args:
            brand (str): Marca a consultar.

        Returns:
            List[Product]: Productos de la marca indicada.
        """
        pass

    @abstractmethod
    def get_by_category(self, category: str) -> List[Product]:
        """
        Obtiene productos de una categoria especifica.

        Args:
            category (str): Categoria a consultar.

        Returns:
            List[Product]: Productos de la categoria indicada.
        """
        pass

    @abstractmethod
    def save(self, product: Product) -> Product:
        """
        Guarda o actualiza un producto.

        Args:
            product (Product): Entidad de producto a persistir.

        Returns:
            Product: Producto persistido.
        """
        pass

    @abstractmethod
    def delete(self, product_id: int) -> bool:
        """
        Elimina un producto por ID.

        Args:
            product_id (int): Identificador del producto.

        Returns:
            bool: `True` si el producto fue eliminado.
        """
        pass


class IChatRepository(ABC):
    """
    Interface para gestionar el historial de conversaciones.
    """

    @abstractmethod
    def save_message(self, message: ChatMessage) -> ChatMessage:
        """
        Guarda un mensaje en el historial.

        Args:
            message (ChatMessage): Mensaje a persistir.

        Returns:
            ChatMessage: Mensaje almacenado.
        """
        pass

    @abstractmethod
    def get_session_history(
        self, session_id: str, limit: Optional[int] = None
    ) -> List[ChatMessage]:
        """
        Obtiene el historial de una sesion en orden cronologico.

        Args:
            session_id (str): Identificador de la sesion.
            limit (Optional[int]): Numero maximo de mensajes a retornar.

        Returns:
            List[ChatMessage]: Historial de mensajes.
        """
        pass

    @abstractmethod
    def delete_session_history(self, session_id: str) -> int:
        """
        Elimina el historial completo de una sesion.

        Args:
            session_id (str): Identificador de la sesion.

        Returns:
            int: Cantidad de mensajes eliminados.
        """
        pass

    @abstractmethod
    def get_recent_messages(self, session_id: str, count: int) -> List[ChatMessage]:
        """
        Obtiene los ultimos N mensajes en orden cronologico.

        Args:
            session_id (str): Identificador de la sesion.
            count (int): Cantidad de mensajes requeridos.

        Returns:
            List[ChatMessage]: Lista de mensajes recientes.
        """
        pass
