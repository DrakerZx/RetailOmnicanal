"""Manejo centralizado de errores de la API."""

import logging

from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import exception_handler

logger = logging.getLogger(__name__)


def manejador_excepciones(exc, context):
    """
    Manejador de excepciones de DRF.

    - Errores conocidos (400, 401, 403, 404, 405...) se responden con el formato
      estándar de DRF.
    - Cualquier otra excepción (error inesperado del servidor) se registra en el
      log y se responde un JSON con código 500, en vez de una página HTML.
    """
    respuesta = exception_handler(exc, context)

    if respuesta is None:
        # Excepción no prevista: se deja traza en el log para depurar.
        logger.exception("Error interno no controlado en la API", exc_info=exc)
        return Response(
            {"detail": "Error interno del servidor."},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

    return respuesta
