"""
Aplicacion FastAPI principal del proyecto.

Este modulo expone los endpoints HTTP para productos, chat, historial y salud
de la aplicacion. Tambien configura CORS y la inicializacion de la base de
datos en el ciclo de vida de la API.
"""

from contextlib import asynccontextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import List

from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session

from src.application.chat_service import ChatService
from src.application.dtos import (
    ChatHistoryDTO,
    ChatMessageRequestDTO,
    ChatMessageResponseDTO,
    ProductDTO,
)
from src.application.product_service import ProductService
from src.domain.exceptions import ChatServiceError, ProductNotFoundError
from src.infrastructure.db.database import get_db, init_db
from src.infrastructure.llm_providers.gemini_service import GeminiService
from src.infrastructure.repositories.chat_repository import SQLChatRepository
from src.infrastructure.repositories.product_repository import SQLProductRepository


@asynccontextmanager
async def lifespan(_: FastAPI):
    """
    Gestiona el ciclo de vida de la aplicacion FastAPI.

    Durante el arranque inicializa la base de datos y carga datos iniciales
    cuando corresponde.

    Args:
        _ (FastAPI): Instancia de la aplicacion.

    Yields:
        None: Control del ciclo de vida hacia FastAPI.
    """
    init_db()
    yield


app = FastAPI(
    title="E-Commerce Chat AI API",
    description="API para consultar productos y conversar con un asistente virtual de zapatos.",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

STATIC_DIR = Path(__file__).resolve().parent / "static"
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


def build_product_service(db: Session) -> ProductService:
    """
    Construye una instancia de `ProductService`.

    Args:
        db (Session): Sesion de base de datos activa.

    Returns:
        ProductService: Servicio listo para usarse en endpoints.
    """
    product_repository = SQLProductRepository(db)
    return ProductService(product_repository)


def build_chat_service(db: Session) -> ChatService:
    """
    Construye una instancia de `ChatService`.

    Args:
        db (Session): Sesion de base de datos activa.

    Returns:
        ChatService: Servicio listo para procesar mensajes.
    """
    product_repository = SQLProductRepository(db)
    chat_repository = SQLChatRepository(db)
    ai_service = GeminiService()
    return ChatService(product_repository, chat_repository, ai_service)


@app.get("/", include_in_schema=False)
def frontend() -> FileResponse:
    """
    Retorna la interfaz web principal del proyecto.

    Returns:
        FileResponse: Archivo HTML del frontend.
    """
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api")
def api_info() -> dict:
    """
    Retorna informacion basica de la API.

    Returns:
        dict: Metadatos generales y lista de endpoints disponibles.

    Example:
        GET /api
    """
    return {
        "name": "E-Commerce Chat AI API",
        "version": "1.0.0",
        "description": "API para productos y chat inteligente de un e-commerce de zapatos.",
        "available_endpoints": [
            "GET /api",
            "GET /products",
            "GET /products/{product_id}",
            "POST /chat",
            "GET /chat/history/{session_id}",
            "DELETE /chat/history/{session_id}",
            "GET /health",
        ],
    }


@app.get("/products", response_model=List[ProductDTO])
def get_products(db: Session = Depends(get_db)) -> List[ProductDTO]:
    """
    Obtiene la lista completa de productos disponibles.

    Args:
        db (Session): Sesion de base de datos inyectada por FastAPI.

    Returns:
        List[ProductDTO]: Lista de productos con toda su informacion.

    Example:
        GET /products
    """
    product_service = build_product_service(db)
    return product_service.get_all_products()


@app.get("/products/{product_id}", response_model=ProductDTO)
def get_product(product_id: int, db: Session = Depends(get_db)) -> ProductDTO:
    """
    Obtiene un producto por su identificador.

    Args:
        product_id (int): Identificador unico del producto.
        db (Session): Sesion de base de datos inyectada por FastAPI.

    Returns:
        ProductDTO: Producto encontrado.

    Raises:
        HTTPException: Si el producto no existe.
    """
    product_service = build_product_service(db)
    try:
        return product_service.get_product_by_id(product_id)
    except ProductNotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error


@app.post("/chat", response_model=ChatMessageResponseDTO)
async def process_chat(
    request: ChatMessageRequestDTO,
    db: Session = Depends(get_db),
) -> ChatMessageResponseDTO:
    """
    Procesa un mensaje del usuario y genera una respuesta del asistente.

    Args:
        request (ChatMessageRequestDTO): Mensaje recibido desde el cliente.
        db (Session): Sesion de base de datos inyectada por FastAPI.

    Returns:
        ChatMessageResponseDTO: Respuesta generada por la IA.

    Raises:
        HTTPException: Si ocurre un error al procesar el mensaje.
    """
    chat_service = build_chat_service(db)
    try:
        return await chat_service.process_message(request)
    except ChatServiceError as error:
        raise HTTPException(status_code=500, detail=str(error)) from error
    except Exception as error:
        raise HTTPException(status_code=500, detail=str(error)) from error


@app.get("/chat/history/{session_id}", response_model=List[ChatHistoryDTO])
def get_chat_history(
    session_id: str,
    limit: int = Query(default=10, ge=1),
    db: Session = Depends(get_db),
) -> List[ChatHistoryDTO]:
    """
    Obtiene el historial de una sesion de chat.

    Args:
        session_id (str): Identificador de la sesion.
        limit (int): Cantidad maxima de mensajes a retornar.
        db (Session): Sesion de base de datos inyectada por FastAPI.

    Returns:
        List[ChatHistoryDTO]: Historial conversacional.
    """
    chat_service = build_chat_service(db)
    try:
        return chat_service.get_session_history(session_id, limit=limit)
    except ChatServiceError as error:
        raise HTTPException(status_code=500, detail=str(error)) from error


@app.delete("/chat/history/{session_id}")
def delete_chat_history(session_id: str, db: Session = Depends(get_db)) -> dict:
    """
    Elimina el historial completo de una sesion.

    Args:
        session_id (str): Identificador de la sesion.
        db (Session): Sesion de base de datos inyectada por FastAPI.

    Returns:
        dict: Cantidad de mensajes eliminados para la sesion.
    """
    chat_service = build_chat_service(db)
    try:
        deleted_count = chat_service.clear_session_history(session_id)
        return {"session_id": session_id, "deleted_messages": deleted_count}
    except ChatServiceError as error:
        raise HTTPException(status_code=500, detail=str(error)) from error


@app.get("/health")
def health_check() -> dict:
    """
    Retorna el estado de salud de la API.

    Returns:
        dict: Estado actual y timestamp UTC.

    Example:
        GET /health
    """
    return {
        "status": "ok",
        "timestamp": datetime.now(UTC).isoformat(),
    }
