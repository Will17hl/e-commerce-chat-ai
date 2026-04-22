"""
Excepciones especificas del dominio.
Representan errores de negocio, no errores tecnicos.
"""


class ProductNotFoundError(Exception):
    """
    Se lanza cuando se busca un producto que no existe.
    """

    def __init__(self, product_id: int = None):
        """
        Inicializa la excepcion de producto no encontrado.

        Args:
            product_id (int, optional): Identificador buscado.
        """
        if product_id is not None:
            self.message = f"Producto con ID {product_id} no encontrado"
        else:
            self.message = "Producto no encontrado"
        super().__init__(self.message)


class InvalidProductDataError(Exception):
    """
    Se lanza cuando los datos de un producto son invalidos.
    """

    def __init__(self, message: str = "Datos de producto invalidos"):
        """
        Inicializa la excepcion de datos invalidos de producto.

        Args:
            message (str): Mensaje descriptivo del error.
        """
        self.message = message
        super().__init__(self.message)


class ChatServiceError(Exception):
    """
    Se lanza cuando hay un error en el servicio de chat.
    """

    def __init__(self, message: str = "Error en el servicio de chat"):
        """
        Inicializa la excepcion del servicio de chat.

        Args:
            message (str): Mensaje descriptivo del error.
        """
        self.message = message
        super().__init__(self.message)
