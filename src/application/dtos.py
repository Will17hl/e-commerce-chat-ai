"""
DTOs de la capa de aplicacion.

Este modulo agrupa los objetos de transferencia de datos utilizados para mover
informacion entre la API, los servicios y otras capas del sistema.
"""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, field_validator


class ProductDTO(BaseModel):
    """
    DTO para transferir datos de productos.

    Este modelo valida automaticamente los tipos y restricciones basicas de
    los productos antes de que lleguen a la capa de dominio.

    Attributes:
        id (Optional[int]): Identificador unico del producto.
        name (str): Nombre del producto.
        brand (str): Marca del producto.
        category (str): Categoria principal.
        size (str): Talla disponible.
        color (str): Color del producto.
        price (float): Precio del producto.
        stock (int): Cantidad disponible.
        description (str): Descripcion comercial del producto.
    """

    id: Optional[int] = None
    name: str
    brand: str
    category: str
    size: str
    color: str
    price: float
    stock: int
    description: str

    @field_validator("price")
    @classmethod
    def price_must_be_positive(cls, value: float) -> float:
        """
        Valida que el precio sea positivo.

        Args:
            value (float): Precio recibido.

        Returns:
            float: Precio validado.

        Raises:
            ValueError: Si el precio es menor o igual a cero.
        """
        if value <= 0:
            raise ValueError("El precio debe ser mayor a 0")
        return value

    @field_validator("stock")
    @classmethod
    def stock_must_be_non_negative(cls, value: int) -> int:
        """
        Valida que el stock no sea negativo.

        Args:
            value (int): Stock recibido.

        Returns:
            int: Stock validado.

        Raises:
            ValueError: Si el stock es negativo.
        """
        if value < 0:
            raise ValueError("El stock no puede ser negativo")
        return value

    model_config = ConfigDict(from_attributes=True)


class ChatMessageRequestDTO(BaseModel):
    """
    DTO para recibir mensajes del usuario.

    Attributes:
        session_id (str): Identificador de la sesion conversacional.
        message (str): Texto enviado por el usuario.
    """

    session_id: str
    message: str

    @field_validator("message")
    @classmethod
    def message_not_empty(cls, value: str) -> str:
        """
        Valida que el mensaje no este vacio.

        Args:
            value (str): Mensaje recibido.

        Returns:
            str: Mensaje validado.

        Raises:
            ValueError: Si el mensaje esta vacio o contiene solo espacios.
        """
        if not value.strip():
            raise ValueError("El mensaje no puede estar vacio")
        return value

    @field_validator("session_id")
    @classmethod
    def session_id_not_empty(cls, value: str) -> str:
        """
        Valida que el identificador de sesion no este vacio.

        Args:
            value (str): Identificador de sesion recibido.

        Returns:
            str: Identificador validado.

        Raises:
            ValueError: Si el session_id esta vacio.
        """
        if not value.strip():
            raise ValueError("session_id no puede estar vacio")
        return value


class ChatMessageResponseDTO(BaseModel):
    """
    DTO para enviar respuestas del chat.

    Attributes:
        session_id (str): Identificador de la sesion.
        user_message (str): Mensaje original del usuario.
        assistant_message (str): Respuesta del asistente virtual.
        timestamp (datetime): Marca de tiempo de la respuesta.
    """

    session_id: str
    user_message: str
    assistant_message: str
    timestamp: datetime


class ChatHistoryDTO(BaseModel):
    """
    DTO para exponer historial de chat.

    Attributes:
        id (int): Identificador del mensaje.
        role (str): Rol del emisor, por ejemplo `user` o `assistant`.
        message (str): Contenido del mensaje.
        timestamp (datetime): Fecha y hora de creacion.
    """

    id: int
    role: str
    message: str
    timestamp: datetime

    model_config = ConfigDict(from_attributes=True)
