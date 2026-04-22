import asyncio
from datetime import UTC, datetime

import pytest

from src.application.chat_service import ChatService
from src.application.dtos import ChatHistoryDTO, ChatMessageRequestDTO, ChatMessageResponseDTO, ProductDTO
from src.application.product_service import ProductService
from src.domain.entities import ChatMessage, Product
from src.domain.exceptions import ChatServiceError, InvalidProductDataError, ProductNotFoundError


class FakeProductRepository:
    def __init__(self, products: list[Product] | None = None) -> None:
        self.products = {product.id: product for product in (products or [])}
        self.next_id = max(self.products.keys(), default=0) + 1

    def get_all(self) -> list[Product]:
        return list(self.products.values())

    def get_by_id(self, product_id: int) -> Product | None:
        return self.products.get(product_id)

    def get_by_brand(self, brand: str) -> list[Product]:
        return [product for product in self.products.values() if product.brand == brand]

    def get_by_category(self, category: str) -> list[Product]:
        return [
            product for product in self.products.values() if product.category == category
        ]

    def save(self, product: Product) -> Product:
        if product.id is None:
            product = Product(
                id=self.next_id,
                name=product.name,
                brand=product.brand,
                category=product.category,
                size=product.size,
                color=product.color,
                price=product.price,
                stock=product.stock,
                description=product.description,
            )
            self.next_id += 1
        self.products[product.id] = product
        return product

    def delete(self, product_id: int) -> bool:
        return self.products.pop(product_id, None) is not None


class FakeChatRepository:
    def __init__(self, messages: list[ChatMessage] | None = None) -> None:
        self.messages = list(messages or [])
        self.next_id = max((message.id or 0 for message in self.messages), default=0) + 1

    def save_message(self, message: ChatMessage) -> ChatMessage:
        saved = ChatMessage(
            id=self.next_id,
            session_id=message.session_id,
            role=message.role,
            message=message.message,
            timestamp=message.timestamp,
        )
        self.next_id += 1
        self.messages.append(saved)
        return saved

    def get_session_history(
        self, session_id: str, limit: int | None = None
    ) -> list[ChatMessage]:
        session_messages = [
            message for message in self.messages if message.session_id == session_id
        ]
        if limit is not None:
            return session_messages[-limit:]
        return session_messages

    def delete_session_history(self, session_id: str) -> int:
        before = len(self.messages)
        self.messages = [
            message for message in self.messages if message.session_id != session_id
        ]
        return before - len(self.messages)

    def get_recent_messages(self, session_id: str, count: int) -> list[ChatMessage]:
        return self.get_session_history(session_id, limit=count)


class FakeAIService:
    def __init__(self, response: str = "Respuesta generada") -> None:
        self.response = response

    async def generate_response(self, user_message: str, products, context) -> str:
        return f"{self.response}: {user_message}"


class FailingAIService:
    async def generate_response(self, user_message: str, products, context) -> str:
        raise RuntimeError("fallo de IA")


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
def product_dto() -> ProductDTO:
    return ProductDTO(
        name="Adidas Ultraboost Light",
        brand="Adidas",
        category="Running",
        size="41",
        color="Blanco",
        price=179.99,
        stock=8,
        description="Tenis premium para correr.",
    )


@pytest.fixture
def sample_chat_messages() -> list[ChatMessage]:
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
    ]


class TestProductService:
    def test_get_all_products_returns_dtos(self, sample_product: Product) -> None:
        service = ProductService(FakeProductRepository([sample_product]))

        result = service.get_all_products()

        assert len(result) == 1
        assert isinstance(result[0], ProductDTO)

    def test_get_product_by_id_returns_dto(self, sample_product: Product) -> None:
        service = ProductService(FakeProductRepository([sample_product]))

        result = service.get_product_by_id(1)

        assert result.id == 1
        assert result.name == sample_product.name

    def test_get_product_by_id_raises_when_product_does_not_exist(self) -> None:
        service = ProductService(FakeProductRepository())

        with pytest.raises(ProductNotFoundError):
            service.get_product_by_id(99)

    def test_create_product_saves_new_product(self, product_dto: ProductDTO) -> None:
        service = ProductService(FakeProductRepository())

        result = service.create_product(product_dto)

        assert result.id == 1
        assert result.name == product_dto.name

    def test_update_product_raises_when_product_does_not_exist(
        self, product_dto: ProductDTO
    ) -> None:
        service = ProductService(FakeProductRepository())

        with pytest.raises(ProductNotFoundError):
            service.update_product(999, product_dto)

    def test_get_available_products_filters_out_zero_stock(self) -> None:
        available = Product(
            id=1,
            name="Disponible",
            brand="Nike",
            category="Running",
            size="42",
            color="Negro",
            price=100,
            stock=5,
            description="Desc",
        )
        unavailable = Product(
            id=2,
            name="Agotado",
            brand="Nike",
            category="Running",
            size="42",
            color="Negro",
            price=100,
            stock=0,
            description="Desc",
        )
        service = ProductService(FakeProductRepository([available, unavailable]))

        result = service.get_available_products()

        assert len(result) == 1
        assert result[0].name == "Disponible"

    def test_search_products_applies_filters(self) -> None:
        products = [
            Product(
                id=1,
                name="Runner",
                brand="Nike",
                category="Running",
                size="42",
                color="Negro",
                price=100,
                stock=5,
                description="Desc",
            ),
            Product(
                id=2,
                name="Casual",
                brand="Puma",
                category="Casual",
                size="40",
                color="Blanco",
                price=80,
                stock=0,
                description="Desc",
            ),
        ]
        service = ProductService(FakeProductRepository(products))

        result = service.search_products(
            {
                "brand": "nike",
                "category": "running",
                "size": "42",
                "color": "negro",
                "min_price": 90,
                "max_price": 120,
                "available_only": True,
            }
        )

        assert len(result) == 1
        assert result[0].name == "Runner"

    def test_delete_product_raises_when_product_does_not_exist(self) -> None:
        service = ProductService(FakeProductRepository())

        with pytest.raises(ProductNotFoundError):
            service.delete_product(55)

    def test_delete_product_returns_true_when_existing(self, sample_product: Product) -> None:
        service = ProductService(FakeProductRepository([sample_product]))

        result = service.delete_product(sample_product.id)

        assert result is True

    def test_create_product_raises_invalid_product_data_error(self) -> None:
        repository = FakeProductRepository()
        service = ProductService(repository)

        invalid_dto = ProductDTO.model_construct(
            id=None,
            name="Producto invalido",
            brand="Nike",
            category="Running",
            size="42",
            color="Negro",
            price=100,
            stock=-5,
            description="Desc",
        )

        with pytest.raises(InvalidProductDataError):
            service.create_product(invalid_dto)


class TestChatService:
    def test_process_message_saves_messages_and_returns_response(
        self, sample_product: Product, sample_chat_messages: list[ChatMessage]
    ) -> None:
        service = ChatService(
            FakeProductRepository([sample_product]),
            FakeChatRepository(sample_chat_messages),
            FakeAIService("Respuesta de IA"),
        )
        request = ChatMessageRequestDTO(
            session_id="session-1",
            message="Quiero unos tenis para correr",
        )

        result = asyncio.run(service.process_message(request))

        assert result.session_id == "session-1"
        assert result.user_message == "Quiero unos tenis para correr"
        assert "Respuesta de IA" in result.assistant_message

    def test_get_session_history_returns_dtos(
        self, sample_product: Product, sample_chat_messages: list[ChatMessage]
    ) -> None:
        service = ChatService(
            FakeProductRepository([sample_product]),
            FakeChatRepository(sample_chat_messages),
            FakeAIService(),
        )

        result = service.get_session_history("session-1", limit=10)

        assert len(result) == 2
        assert result[0].role == "user"

    def test_clear_session_history_returns_deleted_count(
        self, sample_product: Product, sample_chat_messages: list[ChatMessage]
    ) -> None:
        service = ChatService(
            FakeProductRepository([sample_product]),
            FakeChatRepository(sample_chat_messages),
            FakeAIService(),
        )

        deleted_count = service.clear_session_history("session-1")

        assert deleted_count == 2

    def test_process_message_accepts_sync_ai_service(
        self, sample_product: Product, sample_chat_messages: list[ChatMessage]
    ) -> None:
        class SyncAIService:
            def generate_response(self, user_message: str, products, context) -> str:
                return "respuesta sync"

        service = ChatService(
            FakeProductRepository([sample_product]),
            FakeChatRepository(sample_chat_messages),
            SyncAIService(),
        )

        result = asyncio.run(
            service.process_message(
                ChatMessageRequestDTO(session_id="session-1", message="Hola otra vez")
            )
        )

        assert result.assistant_message == "respuesta sync"

    def test_process_message_wraps_ai_errors_as_chat_service_error(
        self, sample_product: Product
    ) -> None:
        service = ChatService(
            FakeProductRepository([sample_product]),
            FakeChatRepository(),
            FailingAIService(),
        )
        request = ChatMessageRequestDTO(
            session_id="session-1",
            message="Hola",
        )

        with pytest.raises(ChatServiceError, match="fallo de IA"):
            asyncio.run(service.process_message(request))

    def test_get_session_history_wraps_repository_errors(self, sample_product: Product) -> None:
        class FailingChatRepository(FakeChatRepository):
            def get_session_history(self, session_id: str, limit: int | None = None):
                raise RuntimeError("error de repo")

        service = ChatService(
            FakeProductRepository([sample_product]),
            FailingChatRepository(),
            FakeAIService(),
        )

        with pytest.raises(ChatServiceError, match="error de repo"):
            service.get_session_history("session-1")

    def test_clear_session_history_wraps_repository_errors(self, sample_product: Product) -> None:
        class FailingChatRepository(FakeChatRepository):
            def delete_session_history(self, session_id: str) -> int:
                raise RuntimeError("error borrando")

        service = ChatService(
            FakeProductRepository([sample_product]),
            FailingChatRepository(),
            FakeAIService(),
        )

        with pytest.raises(ChatServiceError, match="error borrando"):
            service.clear_session_history("session-1")


class TestDTOs:
    def test_product_dto_validators_raise_on_invalid_values(self) -> None:
        with pytest.raises(ValueError):
            ProductDTO(name="X", brand="B", category="C", size="42", color="N", price=0, stock=1, description="D")

        with pytest.raises(ValueError):
            ProductDTO(name="X", brand="B", category="C", size="42", color="N", price=10, stock=-1, description="D")

    def test_chat_message_request_dto_validators_raise_on_empty_fields(self) -> None:
        with pytest.raises(ValueError):
            ChatMessageRequestDTO(session_id="session", message="  ")

        with pytest.raises(ValueError):
            ChatMessageRequestDTO(session_id="  ", message="hola")

    def test_response_and_history_dtos_can_be_constructed(self) -> None:
        now = datetime.now(UTC)
        response = ChatMessageResponseDTO(
            session_id="s1",
            user_message="hola",
            assistant_message="respuesta",
            timestamp=now,
        )
        history = ChatHistoryDTO(id=1, role="user", message="hola", timestamp=now)

        assert response.session_id == "s1"
        assert history.role == "user"
