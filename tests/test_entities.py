from datetime import UTC, datetime

import pytest

from src.domain.entities import ChatContext, ChatMessage, Product


@pytest.fixture
def sample_product() -> Product:
    return Product(
        id=1,
        name="Nike Air Zoom Pegasus 40",
        brand="Nike",
        category="Running",
        size="42",
        color="Negro",
        price=129.99,
        stock=10,
        description="Zapatilla ligera para correr.",
    )


@pytest.fixture
def sample_messages() -> list[ChatMessage]:
    return [
        ChatMessage(
            id=1,
            session_id="session-1",
            role="user",
            message="Hola",
            timestamp=datetime.now(UTC),
        ),
        ChatMessage(
            id=2,
            session_id="session-1",
            role="assistant",
            message="Hola, en que te ayudo?",
            timestamp=datetime.now(UTC),
        ),
        ChatMessage(
            id=3,
            session_id="session-1",
            role="user",
            message="Busco unos zapatos running",
            timestamp=datetime.now(UTC),
        ),
    ]


class TestProduct:
    def test_validates_price_must_be_positive(self) -> None:
        with pytest.raises(ValueError, match="price debe ser mayor a 0"):
            Product(
                id=1,
                name="Producto",
                brand="Nike",
                category="Running",
                size="42",
                color="Negro",
                price=0,
                stock=5,
                description="Desc",
            )

    def test_validates_stock_must_be_non_negative(self) -> None:
        with pytest.raises(ValueError, match="stock no puede ser negativo"):
            Product(
                id=1,
                name="Producto",
                brand="Nike",
                category="Running",
                size="42",
                color="Negro",
                price=100,
                stock=-1,
                description="Desc",
            )

    def test_validates_name_not_empty(self) -> None:
        with pytest.raises(ValueError, match="name no puede estar vacio"):
            Product(
                id=1,
                name="   ",
                brand="Nike",
                category="Running",
                size="42",
                color="Negro",
                price=100,
                stock=5,
                description="Desc",
            )

    def test_is_available_returns_true_when_stock_exists(
        self, sample_product: Product
    ) -> None:
        assert sample_product.is_available() is True

    def test_reduce_stock_updates_stock(self, sample_product: Product) -> None:
        sample_product.reduce_stock(3)
        assert sample_product.stock == 7

    def test_reduce_stock_raises_when_quantity_is_invalid(
        self, sample_product: Product
    ) -> None:
        with pytest.raises(ValueError, match="quantity debe ser positivo"):
            sample_product.reduce_stock(0)

    def test_reduce_stock_raises_when_stock_is_insufficient(
        self, sample_product: Product
    ) -> None:
        with pytest.raises(ValueError, match="no hay suficiente stock disponible"):
            sample_product.reduce_stock(50)


class TestChatMessage:
    def test_validates_role(self) -> None:
        with pytest.raises(ValueError, match="role debe ser 'user' o 'assistant'"):
            ChatMessage(
                id=1,
                session_id="session-1",
                role="system",
                message="Hola",
                timestamp=datetime.now(UTC),
            )

    def test_validates_message_not_empty(self) -> None:
        with pytest.raises(ValueError, match="message no puede estar vacio"):
            ChatMessage(
                id=1,
                session_id="session-1",
                role="user",
                message="  ",
                timestamp=datetime.now(UTC),
            )

    def test_validates_session_id_not_empty(self) -> None:
        with pytest.raises(ValueError, match="session_id no puede estar vacio"):
            ChatMessage(
                id=1,
                session_id=" ",
                role="user",
                message="Hola",
                timestamp=datetime.now(UTC),
            )


class TestChatContext:
    def test_format_for_prompt_returns_formatted_history(
        self, sample_messages: list[ChatMessage]
    ) -> None:
        context = ChatContext(messages=sample_messages, max_messages=6)

        formatted = context.format_for_prompt()

        assert "Usuario: Hola" in formatted
        assert "Asistente: Hola, en que te ayudo?" in formatted
        assert "Usuario: Busco unos zapatos running" in formatted

    def test_get_recent_messages_returns_last_n_messages(
        self, sample_messages: list[ChatMessage]
    ) -> None:
        context = ChatContext(messages=sample_messages, max_messages=2)

        recent_messages = context.get_recent_messages()

        assert len(recent_messages) == 2
        assert recent_messages[0].message == "Hola, en que te ayudo?"
        assert recent_messages[1].message == "Busco unos zapatos running"
