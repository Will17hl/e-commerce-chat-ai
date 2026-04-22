"""
Configuracion principal de base de datos.

Este modulo centraliza la creacion del engine, la fabrica de sesiones y las
funciones utilitarias necesarias para inicializar y exponer la base de datos.
"""

from collections.abc import Generator
import os
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker


DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./data/ecommerce_chat.db")


def _ensure_sqlite_directory(database_url: str) -> None:
    """
    Garantiza que exista la carpeta destino cuando se usa SQLite.

    Args:
        database_url (str): URL configurada para la base de datos.

    Returns:
        None
    """
    sqlite_prefix = "sqlite:///"
    if not database_url.startswith(sqlite_prefix):
        return

    database_path = database_url.removeprefix(sqlite_prefix)
    if database_path == ":memory:":
        return

    path = Path(database_path)
    if not path.is_absolute():
        path = Path.cwd() / path
    path.parent.mkdir(parents=True, exist_ok=True)


_ensure_sqlite_directory(DATABASE_URL)

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False},
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db() -> Generator:
    """
    Provee una sesion de base de datos para FastAPI.

    Returns:
        Generator: Generador que entrega una sesion y la cierra al finalizar.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """
    Inicializa la base de datos creando tablas y cargando datos semilla.

    Returns:
        None

    Note:
        Esta funcion debe ejecutarse antes de iniciar la aplicacion.
    """
    from src.infrastructure.db.init_data import load_initial_data
    from src.infrastructure.db.models import ChatMemoryModel, ProductModel

    Base.metadata.create_all(bind=engine)

    db = SessionLocal()
    try:
        load_initial_data(db)
    finally:
        db.close()
