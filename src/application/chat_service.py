"""
Servicios de aplicacion para el flujo conversacional.

Este modulo contiene la logica de orquestacion del chat con IA. Su
responsabilidad es coordinar productos, historial conversacional y proveedor
LLM para producir respuestas contextuales.
"""

import inspect
from datetime import UTC, datetime
from typing import List, Optional

from src.application.dtos import (
    ChatHistoryDTO,
    ChatMessageRequestDTO,
    ChatMessageResponseDTO,
)
from src.domain.entities import ChatContext, ChatMessage
from src.domain.exceptions import ChatServiceError
from src.domain.repositories import IChatRepository, IProductRepository


class ChatService:
    """
    Servicio de aplicacion para gestionar el chat con IA.

    Este servicio orquesta la interaccion entre el repositorio de productos,
    el repositorio de chat y el servicio de IA para proporcionar respuestas
    contextuales a los usuarios.

    Attributes:
        product_repository (IProductRepository): Repositorio de productos.
        chat_repository (IChatRepository): Repositorio de historial de chat.
        ai_service (object): Servicio de IA utilizado para generar respuestas.
    """

    def __init__(
        self,
        product_repository: IProductRepository,
        chat_repository: IChatRepository,
        ai_service,
    ) -> None:
        """
        Inicializa el servicio de chat.

        Args:
            product_repository (IProductRepository): Repositorio de productos.
            chat_repository (IChatRepository): Repositorio de mensajes.
            ai_service (object): Servicio LLM con metodo `generate_response`.
        """
        self.product_repository = product_repository
        self.chat_repository = chat_repository
        self.ai_service = ai_service

    async def process_message(
        self, request: ChatMessageRequestDTO
    ) -> ChatMessageResponseDTO:
        """
        Procesa un mensaje del usuario y genera una respuesta con IA.

        Este metodo obtiene productos, recupera el contexto reciente, solicita
        una respuesta al servicio de IA y guarda tanto el mensaje del usuario
        como la respuesta del asistente.

        Args:
            request (ChatMessageRequestDTO): Mensaje del usuario con session_id.

        Returns:
            ChatMessageResponseDTO: Respuesta generada por la IA con timestamp.

        Raises:
            ChatServiceError: Si ocurre un error durante el procesamiento.
        """
        try:
            products = self.product_repository.get_all()
            recent_history = self.chat_repository.get_recent_messages(
                request.session_id, count=6
            )
            context = ChatContext(messages=recent_history, max_messages=6)

            assistant_response = await self._generate_response(
                user_message=request.message,
                products=products,
                context=context,
            )

            user_message = ChatMessage(
                id=None,
                session_id=request.session_id,
                role="user",
                message=request.message,
                timestamp=datetime.now(UTC),
            )
            saved_user_message = self.chat_repository.save_message(user_message)

            assistant_message = ChatMessage(
                id=None,
                session_id=request.session_id,
                role="assistant",
                message=assistant_response,
                timestamp=datetime.now(UTC),
            )
            saved_assistant_message = self.chat_repository.save_message(
                assistant_message
            )

            return ChatMessageResponseDTO(
                session_id=request.session_id,
                user_message=saved_user_message.message,
                assistant_message=saved_assistant_message.message,
                timestamp=saved_assistant_message.timestamp,
            )
        except ChatServiceError:
            raise
        except Exception as error:
            raise ChatServiceError(str(error)) from error

    def get_session_history(
        self, session_id: str, limit: Optional[int] = None
    ) -> List[ChatHistoryDTO]:
        """
        Obtiene el historial de una sesion de chat.

        Args:
            session_id (str): Identificador de la sesion.
            limit (Optional[int]): Cantidad maxima de mensajes a retornar.

        Returns:
            List[ChatHistoryDTO]: Historial conversacional convertido a DTOs.

        Raises:
            ChatServiceError: Si hay un error al consultar el repositorio.
        """
        try:
            history = self.chat_repository.get_session_history(session_id, limit=limit)
            return [ChatHistoryDTO.model_validate(message) for message in history]
        except Exception as error:
            raise ChatServiceError(str(error)) from error

    def clear_session_history(self, session_id: str) -> int:
        """
        Elimina el historial completo de una sesion.

        Args:
            session_id (str): Identificador de la sesion.

        Returns:
            int: Cantidad de mensajes eliminados.

        Raises:
            ChatServiceError: Si ocurre un error en el repositorio.
        """
        try:
            return self.chat_repository.delete_session_history(session_id)
        except Exception as error:
            raise ChatServiceError(str(error)) from error

    async def _generate_response(
        self, user_message: str, products, context: ChatContext
    ) -> str:
        """
        Genera una respuesta usando el servicio de IA configurado.

        Este metodo soporta servicios de IA tanto sincronicos como asincronicos.

        Args:
            user_message (str): Mensaje actual del usuario.
            products (object): Coleccion de productos disponible para contexto.
            context (ChatContext): Historial conversacional reciente.

        Returns:
            str: Respuesta final convertida a texto.
        """
        response = self.ai_service.generate_response(
            user_message=user_message,
            products=products,
            context=context,
        )
        if inspect.isawaitable(response):
            response = await response
        return str(response)
