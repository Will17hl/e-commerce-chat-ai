"""
Repositorio SQLAlchemy para historial de chat.

Este modulo implementa el acceso persistente a mensajes conversacionales usando
una sesion ORM de SQLAlchemy.
"""

from sqlalchemy.orm import Session

from src.domain.entities import ChatMessage
from src.domain.repositories import IChatRepository
from src.infrastructure.db.models import ChatMemoryModel


class SQLChatRepository(IChatRepository):
    """
    Implementacion SQL del repositorio de chat.

    Attributes:
        db (Session): Sesion activa de SQLAlchemy.
    """

    def __init__(self, db: Session) -> None:
        """
        Inicializa el repositorio de chat.

        Args:
            db (Session): Sesion de SQLAlchemy inyectada.
        """
        self.db = db

    def save_message(self, message: ChatMessage) -> ChatMessage:
        """
        Guarda un mensaje en la base de datos.

        Args:
            message (ChatMessage): Mensaje a persistir.

        Returns:
            ChatMessage: Mensaje almacenado con ID asignado.
        """
        model = self._entity_to_model(message)
        self.db.add(model)
        self.db.commit()
        self.db.refresh(model)
        return self._model_to_entity(model)

    def get_session_history(
        self, session_id: str, limit: int | None = None
    ) -> list[ChatMessage]:
        """
        Obtiene el historial de una sesion en orden cronologico.

        Args:
            session_id (str): Identificador de la sesion.
            limit (int | None): Cantidad maxima de mensajes.

        Returns:
            list[ChatMessage]: Historial conversacional ordenado.
        """
        if limit is not None:
            models = (
                self.db.query(ChatMemoryModel)
                .filter(ChatMemoryModel.session_id == session_id)
                .order_by(ChatMemoryModel.timestamp.desc(), ChatMemoryModel.id.desc())
                .limit(limit)
                .all()
            )
            models.reverse()
            return [self._model_to_entity(model) for model in models]

        models = (
            self.db.query(ChatMemoryModel)
            .filter(ChatMemoryModel.session_id == session_id)
            .order_by(ChatMemoryModel.timestamp.asc(), ChatMemoryModel.id.asc())
            .all()
        )
        return [self._model_to_entity(model) for model in models]

    def delete_session_history(self, session_id: str) -> int:
        """
        Elimina todo el historial de una sesion.

        Args:
            session_id (str): Identificador de la sesion.

        Returns:
            int: Cantidad de registros eliminados.
        """
        deleted_count = (
            self.db.query(ChatMemoryModel)
            .filter(ChatMemoryModel.session_id == session_id)
            .delete()
        )
        self.db.commit()
        return deleted_count

    def get_recent_messages(self, session_id: str, count: int) -> list[ChatMessage]:
        """
        Obtiene los ultimos N mensajes en orden cronologico.

        Args:
            session_id (str): Identificador de la sesion.
            count (int): Cantidad de mensajes a retornar.

        Returns:
            list[ChatMessage]: Lista de mensajes recientes.
        """
        models = (
            self.db.query(ChatMemoryModel)
            .filter(ChatMemoryModel.session_id == session_id)
            .order_by(ChatMemoryModel.timestamp.desc(), ChatMemoryModel.id.desc())
            .limit(count)
            .all()
        )
        models.reverse()
        return [self._model_to_entity(model) for model in models]

    def _model_to_entity(self, model: ChatMemoryModel) -> ChatMessage:
        """
        Convierte un modelo ORM a entidad de chat.

        Args:
            model (ChatMemoryModel): Modelo ORM.

        Returns:
            ChatMessage: Entidad del dominio equivalente.
        """
        return ChatMessage(
            id=model.id,
            session_id=model.session_id,
            role=model.role,
            message=model.message,
            timestamp=model.timestamp,
        )

    def _entity_to_model(self, entity: ChatMessage) -> ChatMemoryModel:
        """
        Convierte una entidad del dominio a modelo ORM.

        Args:
            entity (ChatMessage): Entidad a convertir.

        Returns:
            ChatMemoryModel: Modelo ORM equivalente.
        """
        return ChatMemoryModel(
            id=entity.id,
            session_id=entity.session_id,
            role=entity.role,
            message=entity.message,
            timestamp=entity.timestamp,
        )
