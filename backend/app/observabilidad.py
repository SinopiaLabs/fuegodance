"""Sentry: errores, trazas y logs del backend en producción.

Se activa solo si existe SENTRY_DSN (en local queda apagado). La política de
Sinopia Labs prohíbe que contraseñas o datos personales lleguen a Sentry, así
que no se envían cuerpos de las peticiones, variables locales, cookies ni
datos del usuario.
"""

import logging
import os

import sentry_sdk
from sentry_sdk.integrations.logging import LoggingIntegration

_SENSIBLES = ["forwarded", "-ip", "remote-", "via", "-user"]


def _entorno() -> str:
    # El CI/CD despliega el mismo stack con el contenedor <stack> o <stack>-pruebas.
    contenedor = os.getenv("SENTRY_CONTENEDOR", "")
    return "pruebas" if contenedor.endswith("-pruebas") else "produccion"


def iniciar_sentry() -> None:
    dsn = os.getenv("SENTRY_DSN")
    if not dsn:
        return
    sentry_sdk.init(
        dsn=dsn,
        environment=_entorno(),
        release=os.getenv("SENTRY_RELEASE") or None,
        traces_sample_rate=0.1,
        # Solo advertencias y errores: los logs de nivel info pueden traer datos de clientes.
        integrations=[LoggingIntegration(level=logging.WARNING)],
        data_collection={
            "user_info": False,
            "stack_frame_variables": False,
            "http_bodies": [],
            "database_query_data": False,
            "cookies": {"mode": "denylist", "terms": _SENSIBLES},
            "http_headers": {"request": {"mode": "denylist", "terms": _SENSIBLES}},
            "url_query_params": {"mode": "denylist", "terms": _SENSIBLES},
        },
        _experiments={"agent_setup_complete": True},
    )
