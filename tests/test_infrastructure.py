from __future__ import annotations

import asyncio
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from src.domain.entities import ChatContext, ChatMessage, Product
from src.domain.exceptions import ChatServiceError
from src.infrastructure.db import database
from src.infrastructure.db.database import Base
from src.infrastructure.db.init_data import load_initial_data
from src.infrastructure.db.models import ChatMemoryModel, ProductModel
from src.infrastructure.llm_providers.gemini_service import GeminiService
from src.infrastructure.repositories.chat_repository import SQLChatRepository
from src.infrastructure.repositories.product_repository import SQLProductRepository


@pytest.fixture
def sqlite_session():
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


def make_product(
    product_id: int | None = None,
    name: str = "Producto Demo",
    brand: str = "Nike",
    category: str = "Running",
) -> Product:
    return Product(
        id=product_id,
        name=name,
        brand=brand,
        category=category,
        size="42",
        color="Negro",
        price=100.0,
        stock=5,
        description="Producto de prueba",
    )


def make_message(
    message_id: int | None = None,
    session_id: str = "session-1",
    role: str = "user",
    message: str = "Hola",
) -> ChatMessage:
    return ChatMessage(
        id=message_id,
        session_id=session_id,
        role=role,
        message=message,
        timestamp=datetime.now(UTC),
    )


class TestSQLProductRepository:
    def test_crud_operations_work(self, sqlite_session) -> None:
        repository = SQLProductRepository(sqlite_session)

        created = repository.save(make_product(name="Nuevo", brand="Adidas"))
        fetched = repository.get_by_id(created.id)
        by_brand = repository.get_by_brand("Adidas")
        by_category = repository.get_by_category("Running")
        created.stock = 9
        updated = repository.save(created)
        deleted = repository.delete(created.id)

        assert created.id is not None
        assert fetched is not None and fetched.name == "Nuevo"
        assert len(by_brand) == 1
        assert len(by_category) == 1
        assert updated.stock == 9
        assert deleted is True
        assert repository.get_by_id(created.id) is None

    def test_delete_returns_false_when_product_does_not_exist(self, sqlite_session) -> None:
        repository = SQLProductRepository(sqlite_session)

        assert repository.delete(999) is False

    def test_get_all_returns_domain_entities(self, sqlite_session) -> None:
        repository = SQLProductRepository(sqlite_session)
        repository.save(make_product(name="Uno"))
        repository.save(make_product(name="Dos", brand="Puma"))

        result = repository.get_all()

        assert len(result) == 2
        assert all(isinstance(product, Product) for product in result)


class TestSQLChatRepository:
    def test_chat_repository_history_recent_and_delete(self, sqlite_session) -> None:
        repository = SQLChatRepository(sqlite_session)
        repository.save_message(make_message(role="user", message="Hola"))
        repository.save_message(make_message(role="assistant", message="Hola, en que te ayudo?"))
        repository.save_message(make_message(role="user", message="Busco algo casual"))

        history = repository.get_session_history("session-1")
        limited = repository.get_session_history("session-1", limit=2)
        recent = repository.get_recent_messages("session-1", 2)
        deleted = repository.delete_session_history("session-1")

        assert [message.role for message in history] == ["user", "assistant", "user"]
        assert [message.message for message in limited] == [
            "Hola, en que te ayudo?",
            "Busco algo casual",
        ]
        assert [message.message for message in recent] == [
            "Hola, en que te ayudo?",
            "Busco algo casual",
        ]
        assert deleted == 3
        assert repository.get_session_history("session-1") == []


class TestDatabaseInfrastructure:
    def test_ensure_sqlite_directory_creates_parent_folder(self) -> None:
        base_dir = Path("data/test_sqlite_dir")
        target = base_dir / "nested" / "db.sqlite3"
        if base_dir.exists():
            import shutil

            shutil.rmtree(base_dir)

        database._ensure_sqlite_directory(f"sqlite:///{target}")

        assert target.parent.exists()
        import shutil

        shutil.rmtree(base_dir)

    def test_ensure_sqlite_directory_ignores_memory_and_non_sqlite(self) -> None:
        database._ensure_sqlite_directory("sqlite:///:memory:")
        database._ensure_sqlite_directory("postgresql://localhost/test")
        assert True

    def test_get_db_yields_and_closes_session(self, monkeypatch) -> None:
        closed = {"value": False}

        class DummySession:
            def close(self) -> None:
                closed["value"] = True

        monkeypatch.setattr(database, "SessionLocal", lambda: DummySession())

        generator = database.get_db()
        session = next(generator)

        assert session is not None
        with pytest.raises(StopIteration):
            next(generator)
        assert closed["value"] is True

    def test_init_db_creates_tables_and_loads_initial_data(self, monkeypatch) -> None:
        engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
        TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

        monkeypatch.setattr(database, "engine", engine)
        monkeypatch.setattr(database, "SessionLocal", TestingSessionLocal)

        database.init_db()

        session = TestingSessionLocal()
        try:
            assert session.query(ProductModel).count() == 10
            assert session.query(ChatMemoryModel).count() == 0
        finally:
            session.close()
            engine.dispose()

    def test_load_initial_data_is_idempotent(self, sqlite_session) -> None:
        load_initial_data(sqlite_session)
        first_count = sqlite_session.query(ProductModel).count()
        load_initial_data(sqlite_session)
        second_count = sqlite_session.query(ProductModel).count()

        assert first_count == 10
        assert second_count == 10


class TestGeminiService:
    def test_init_raises_when_api_key_missing(self, monkeypatch) -> None:
        monkeypatch.delenv("GEMINI_API_KEY", raising=False)
        monkeypatch.setattr("src.infrastructure.llm_providers.gemini_service.load_dotenv", lambda: None)

        with pytest.raises(ChatServiceError, match="GEMINI_API_KEY no esta configurada"):
            GeminiService()

    def test_format_products_info_and_build_prompt(self, monkeypatch) -> None:
        monkeypatch.setenv("GEMINI_API_KEY", "test-key")
        monkeypatch.setattr(
            "src.infrastructure.llm_providers.gemini_service.genai.Client",
            lambda api_key: SimpleNamespace(models=SimpleNamespace()),
        )
        service = GeminiService()
        context = ChatContext(messages=[make_message(role="user", message="Necesito ayuda")])

        products_info = service.format_products_info([make_product(name="Pegasus 40")])
        prompt = service._build_prompt("Que recomiendas?", [make_product(name="Pegasus 40")], context)

        assert "- Pegasus 40 | Nike | $100.00 | Stock: 5" in products_info
        assert "PRODUCTOS DISPONIBLES:" in prompt
        assert "Usuario: Necesito ayuda" in prompt
        assert "Usuario: Que recomiendas?" in prompt

    def test_format_products_info_returns_fallback_when_empty(self, monkeypatch) -> None:
        monkeypatch.setenv("GEMINI_API_KEY", "test-key")
        monkeypatch.setattr(
            "src.infrastructure.llm_providers.gemini_service.genai.Client",
            lambda api_key: SimpleNamespace(models=SimpleNamespace()),
        )
        service = GeminiService()

        assert service.format_products_info([]) == "- No hay productos disponibles en este momento"

    def test_generate_response_returns_text(self, monkeypatch) -> None:
        class FakeModels:
            def generate_content(self, model, contents):
                return SimpleNamespace(text="Respuesta de Gemini")

        monkeypatch.setenv("GEMINI_API_KEY", "test-key")
        monkeypatch.setattr(
            "src.infrastructure.llm_providers.gemini_service.genai.Client",
            lambda api_key: SimpleNamespace(models=FakeModels()),
        )
        service = GeminiService()

        result = asyncio.run(
            service.generate_response(
                "Hola",
                [make_product()],
                ChatContext(messages=[]),
            )
        )

        assert result == "Respuesta de Gemini"

    def test_generate_response_retries_transient_errors(self, monkeypatch) -> None:
        attempts = {"count": 0}

        class FakeModels:
            def generate_content(self, model, contents):
                attempts["count"] += 1
                if attempts["count"] < 3:
                    raise RuntimeError("503 UNAVAILABLE")
                return SimpleNamespace(text="Respuesta final")

        monkeypatch.setenv("GEMINI_API_KEY", "test-key")
        monkeypatch.setattr(
            "src.infrastructure.llm_providers.gemini_service.genai.Client",
            lambda api_key: SimpleNamespace(models=FakeModels()),
        )

        async def fake_sleep(_: int) -> None:
            return None

        monkeypatch.setattr("src.infrastructure.llm_providers.gemini_service.asyncio.sleep", fake_sleep)
        service = GeminiService()

        result = asyncio.run(
            service.generate_response("Hola", [make_product()], ChatContext(messages=[]))
        )

        assert result == "Respuesta final"
        assert attempts["count"] == 3

    def test_generate_response_raises_when_response_has_no_text(self, monkeypatch) -> None:
        class FakeModels:
            def generate_content(self, model, contents):
                return SimpleNamespace(text="")

        monkeypatch.setenv("GEMINI_API_KEY", "test-key")
        monkeypatch.setattr(
            "src.infrastructure.llm_providers.gemini_service.genai.Client",
            lambda api_key: SimpleNamespace(models=FakeModels()),
        )
        service = GeminiService()

        with pytest.raises(ChatServiceError, match="Gemini no retorno texto"):
            asyncio.run(
                service.generate_response("Hola", [make_product()], ChatContext(messages=[]))
            )

    def test_generate_response_raises_on_non_transient_error(self, monkeypatch) -> None:
        class FakeModels:
            def generate_content(self, model, contents):
                raise RuntimeError("boom")

        monkeypatch.setenv("GEMINI_API_KEY", "test-key")
        monkeypatch.setattr(
            "src.infrastructure.llm_providers.gemini_service.genai.Client",
            lambda api_key: SimpleNamespace(models=FakeModels()),
        )
        service = GeminiService()

        with pytest.raises(ChatServiceError, match="Error llamando a Gemini: boom"):
            asyncio.run(
                service.generate_response("Hola", [make_product()], ChatContext(messages=[]))
            )
