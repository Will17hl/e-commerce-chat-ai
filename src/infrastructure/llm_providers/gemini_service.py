"""
Integracion con Google Gemini.

Este modulo encapsula la construccion de prompts y la comunicacion con el
modelo `gemini-2.5-flash` para generar respuestas conversacionales.
"""

import asyncio
import os
from typing import Iterable

from dotenv import load_dotenv
from google import genai

from src.domain.entities import ChatContext, Product
from src.domain.exceptions import ChatServiceError


class GeminiService:
    """
    Servicio de infraestructura para generar respuestas con Gemini.

    Attributes:
        api_key (str): Clave de acceso a la API de Gemini.
        model_name (str): Nombre del modelo configurado.
        client (genai.Client): Cliente del SDK oficial de Google GenAI.
    """

    def __init__(self) -> None:
        """
        Inicializa el cliente de Gemini usando variables de entorno.

        Raises:
            ChatServiceError: Si la variable `GEMINI_API_KEY` no existe.
        """
        load_dotenv()

        self.api_key = os.getenv("GEMINI_API_KEY")
        if not self.api_key:
            raise ChatServiceError("GEMINI_API_KEY no esta configurada")

        self.model_name = "gemini-2.5-flash"
        self.client = genai.Client(api_key=self.api_key)

    async def generate_response(
        self, user_message: str, products: list[Product], context: ChatContext
    ) -> str:
        """
        Genera una respuesta usando Gemini.

        Args:
            user_message (str): Mensaje actual del usuario.
            products (list[Product]): Lista de productos disponibles.
            context (ChatContext): Contexto conversacional reciente.

        Returns:
            str: Texto generado por el modelo.

        Raises:
            ChatServiceError: Si ocurre un error en la API o no se obtiene texto.
        """
        prompt = self._build_prompt(
            user_message=user_message,
            products=products,
            context=context,
        )

        response = None
        last_error = None
        for attempt in range(3):
            try:
                response = await asyncio.to_thread(
                    self.client.models.generate_content,
                    model=self.model_name,
                    contents=prompt,
                )
                break
            except Exception as error:
                last_error = error
                if attempt < 2 and self._is_transient_error(error):
                    await asyncio.sleep(2**attempt)
                    continue
                if self._is_transient_error(error):
                    raise ChatServiceError(
                        "El asistente esta recibiendo mucha demanda en este momento. "
                        "Intenta de nuevo en unos segundos."
                    ) from error
                raise ChatServiceError(f"Error llamando a Gemini: {error}") from error

        text = getattr(response, "text", None)
        if not text:
            if last_error is not None:
                raise ChatServiceError(f"Error llamando a Gemini: {last_error}")
            raise ChatServiceError("Gemini no retorno texto en la respuesta")
        return text.strip()

    def format_products_info(self, products: Iterable[Product]) -> str:
        """
        Convierte una lista de productos a texto legible para el prompt.

        Args:
            products (Iterable[Product]): Productos a formatear.

        Returns:
            str: Texto con una linea por producto.
        """
        product_lines = []
        for product in products:
            product_lines.append(
                f"- {product.name} | {product.brand} | ${product.price:.2f} | Stock: {product.stock}"
            )

        if not product_lines:
            return "- No hay productos disponibles en este momento"
        return "\n".join(product_lines)

    def _build_prompt(
        self, user_message: str, products: list[Product], context: ChatContext
    ) -> str:
        """
        Construye el prompt completo enviado a Gemini.

        Args:
            user_message (str): Mensaje actual del usuario.
            products (list[Product]): Productos disponibles.
            context (ChatContext): Contexto de conversacion.

        Returns:
            str: Prompt final listo para el modelo.
        """
        products_info = self.format_products_info(products)
        conversation_history = context.format_for_prompt().strip()
        if not conversation_history:
            conversation_history = "No hay historial previo."

        return f"""
Eres un asistente virtual experto en ventas de zapatos para un e-commerce.
Tu objetivo es ayudar a los clientes a encontrar los zapatos perfectos.

PRODUCTOS DISPONIBLES:
{products_info}

INSTRUCCIONES:
- Se amigable y profesional
- Usa el contexto de la conversacion anterior
- Recomienda productos especificos cuando sea apropiado
- Menciona precios, tallas y disponibilidad
- Si no tienes informacion, se honesto

HISTORIAL DE CONVERSACION:
{conversation_history}

Usuario: {user_message}

Asistente:
""".strip()

    def _is_transient_error(self, error: Exception) -> bool:
        """
        Determina si un error de Gemini es transitorio y reintentable.

        Args:
            error (Exception): Excepcion capturada.

        Returns:
            bool: `True` si el error parece temporal.
        """
        error_message = str(error)
        return (
            "503" in error_message
            or "429" in error_message
            or "UNAVAILABLE" in error_message
        )
