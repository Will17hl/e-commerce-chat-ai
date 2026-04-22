from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from src.domain.exceptions import ChatServiceError
from src.infrastructure.api import main
from src.infrastructure.db.database import Base
from src.infrastructure.db.init_data import load_initial_data


class FakeGeminiService:
    async def generate_response(self, user_message, products, context):
        return f"Respuesta fake para: {user_message}"


class FailingGeminiService:
    async def generate_response(self, user_message, products, context):
        raise ChatServiceError("fallo forzado")


@pytest.fixture
def client_with_fake_gemini(monkeypatch):
    monkeypatch.setattr(main, "GeminiService", FakeGeminiService)
    monkeypatch.setattr(main, "init_db", lambda: None)

    test_db_path = Path("data/test_api.db")
    if test_db_path.exists():
        test_db_path.unlink()

    engine = create_engine(
        f"sqlite:///{test_db_path}",
        connect_args={"check_same_thread": False},
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)
    session = TestingSessionLocal()
    load_initial_data(session)
    session.close()

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    main.app.dependency_overrides[main.get_db] = override_get_db

    with TestClient(main.app) as client:
        yield client

    main.app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=engine)
    engine.dispose()
    if test_db_path.exists():
        test_db_path.unlink()


class TestAPI:
    def test_root_returns_frontend_html(self, client_with_fake_gemini: TestClient) -> None:
        response = client_with_fake_gemini.get("/")

        assert response.status_code == 200
        assert "text/html" in response.headers["content-type"]
        assert "E-Commerce Chat AI" in response.text

    def test_api_info_returns_metadata(self, client_with_fake_gemini: TestClient) -> None:
        response = client_with_fake_gemini.get("/api")

        assert response.status_code == 200
        assert response.json()["version"] == "1.0.0"

    def test_health_returns_status(self, client_with_fake_gemini: TestClient) -> None:
        response = client_with_fake_gemini.get("/health")

        assert response.status_code == 200
        assert response.json()["status"] == "ok"

    def test_products_returns_seeded_products(self, client_with_fake_gemini: TestClient) -> None:
        response = client_with_fake_gemini.get("/products")

        assert response.status_code == 200
        assert len(response.json()) == 10

    def test_product_detail_returns_404_for_missing_product(
        self, client_with_fake_gemini: TestClient
    ) -> None:
        response = client_with_fake_gemini.get("/products/999999")

        assert response.status_code == 404

    def test_chat_flow_history_and_delete(self, client_with_fake_gemini: TestClient) -> None:
        chat_response = client_with_fake_gemini.post(
            "/chat",
            json={"session_id": "api-session", "message": "Busco zapatos casuales"},
        )
        history_response = client_with_fake_gemini.get("/chat/history/api-session?limit=10")
        delete_response = client_with_fake_gemini.delete("/chat/history/api-session")
        history_after_delete = client_with_fake_gemini.get("/chat/history/api-session?limit=10")

        assert chat_response.status_code == 200
        assert "Respuesta fake" in chat_response.json()["assistant_message"]
        assert history_response.status_code == 200
        assert len(history_response.json()) == 2
        assert delete_response.status_code == 200
        assert delete_response.json()["deleted_messages"] == 2
        assert history_after_delete.json() == []

    def test_chat_returns_500_when_ai_service_fails(self, monkeypatch) -> None:
        monkeypatch.setattr(main, "GeminiService", FailingGeminiService)
        monkeypatch.setattr(main, "init_db", lambda: None)

        test_db_path = Path("data/test_api_error.db")
        if test_db_path.exists():
            test_db_path.unlink()

        engine = create_engine(
            f"sqlite:///{test_db_path}",
            connect_args={"check_same_thread": False},
        )
        TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
        Base.metadata.create_all(bind=engine)
        session = TestingSessionLocal()
        load_initial_data(session)
        session.close()

        def override_get_db():
            db = TestingSessionLocal()
            try:
                yield db
            finally:
                db.close()

        main.app.dependency_overrides[main.get_db] = override_get_db
        with TestClient(main.app) as client:
            response = client.post(
                "/chat",
                json={"session_id": "error-session", "message": "Hola"},
            )

        main.app.dependency_overrides.clear()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()
        if test_db_path.exists():
            test_db_path.unlink()

        assert response.status_code == 500
        assert "fallo forzado" in response.json()["detail"]
