from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Optional


@dataclass(slots=True)
class Product:
    """
    Entidad que representa un producto en el e-commerce.

    Esta clase encapsula la logica de negocio relacionada con productos,
    incluyendo validaciones de precio, stock y disponibilidad.

    Attributes:
        id (Optional[int]): Identificador unico del producto.
        name (str): Nombre del producto.
        brand (str): Marca comercial.
        category (str): Categoria principal del producto.
        size (str): Talla disponible.
        color (str): Color del producto.
        price (float): Precio del producto, debe ser mayor a cero.
        stock (int): Cantidad disponible en inventario.
        description (str): Descripcion comercial del producto.
    """

    id: Optional[int]
    name: str
    brand: str
    category: str
    size: str
    color: str
    price: float
    stock: int
    description: str

    def __post_init__(self) -> None:
        """
        Ejecuta validaciones despues de crear la entidad.

        Raises:
            ValueError: Si el precio es invalido, el stock es negativo o el
                nombre esta vacio.
        """
        if self.price <= 0:
            raise ValueError("price debe ser mayor a 0")
        if self.stock < 0:
            raise ValueError("stock no puede ser negativo")
        if not self.name.strip():
            raise ValueError("name no puede estar vacio")

    def is_available(self) -> bool:
        """
        Indica si el producto tiene stock disponible.

        Returns:
            bool: `True` si el stock es mayor a cero.
        """
        return self.stock > 0

    def reduce_stock(self, quantity: int) -> None:
        """
        Reduce el stock del producto en la cantidad indicada.

        Args:
            quantity (int): Cantidad a descontar del inventario.

        Raises:
            ValueError: Si la cantidad es invalida o supera el stock actual.
        """
        if quantity <= 0:
            raise ValueError("quantity debe ser positivo")
        if quantity > self.stock:
            raise ValueError("no hay suficiente stock disponible")
        self.stock -= quantity

    def increase_stock(self, quantity: int) -> None:
        """
        Incrementa el stock del producto.

        Args:
            quantity (int): Cantidad a sumar al inventario.

        Raises:
            ValueError: Si la cantidad es menor o igual a cero.
        """
        if quantity <= 0:
            raise ValueError("quantity debe ser positivo")
        self.stock += quantity


@dataclass(slots=True)
class ChatMessage:
    """
    Entidad que representa un mensaje en el chat.

    Attributes:
        id (Optional[int]): Identificador del mensaje.
        session_id (str): Identificador de la sesion conversacional.
        role (str): Rol del emisor, por ejemplo `user` o `assistant`.
        message (str): Contenido textual del mensaje.
        timestamp (datetime): Momento de creacion del mensaje.
    """

    id: Optional[int]
    session_id: str
    role: str
    message: str
    timestamp: datetime

    def __post_init__(self) -> None:
        """
        Ejecuta validaciones del mensaje despues de instanciarlo.

        Raises:
            ValueError: Si el rol, el mensaje o la sesion son invalidos.
        """
        if self.role not in {"user", "assistant"}:
            raise ValueError("role debe ser 'user' o 'assistant'")
        if not self.message.strip():
            raise ValueError("message no puede estar vacio")
        if not self.session_id.strip():
            raise ValueError("session_id no puede estar vacio")

    def is_from_user(self) -> bool:
        """
        Indica si el mensaje fue enviado por el usuario.

        Returns:
            bool: `True` cuando el rol es `user`.
        """
        return self.role == "user"

    def is_from_assistant(self) -> bool:
        """
        Indica si el mensaje fue enviado por el asistente.

        Returns:
            bool: `True` cuando el rol es `assistant`.
        """
        return self.role == "assistant"


@dataclass(slots=True)
class ChatContext:
    """
    Value Object que encapsula el contexto de una conversacion.
    Mantiene los mensajes recientes para dar coherencia al chat.

    Attributes:
        messages (List[ChatMessage]): Historial de mensajes disponible.
        max_messages (int): Numero maximo de mensajes a considerar.
    """

    messages: List[ChatMessage] = field(default_factory=list)
    max_messages: int = 6

    def get_recent_messages(self) -> List[ChatMessage]:
        """
        Obtiene los ultimos mensajes segun `max_messages`.

        Returns:
            List[ChatMessage]: Mensajes recientes del contexto.
        """
        return self.messages[-self.max_messages :]

    def format_for_prompt(self) -> str:
        """
        Formatea el historial reciente para incluirlo en un prompt.

        Returns:
            str: Texto multilinea con etiquetas de Usuario y Asistente.
        """
        formatted_messages = []
        for message in self.get_recent_messages():
            speaker = "Usuario" if message.is_from_user() else "Asistente"
            formatted_messages.append(f"{speaker}: {message.message}")
        return "\n".join(formatted_messages)
