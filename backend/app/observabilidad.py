"""Sentry: errores, trazas y logs del backend en producción.

Se activa solo si existe SENTRY_DSN (en local queda apagado). La política de
Sinopia Labs prohíbe que contraseñas o datos personales lleguen a Sentry, así
que no se envían cuerpos de las peticiones, variables locales, cookies ni
datos del usuario.
"""

import logging
import os
import re

import sentry_sdk
from sentry_sdk.integrations.logging import LoggingIntegration

_SENSIBLES = ["forwarded", "-ip", "remote-", "via", "-user"]

# Los errores de SQLAlchemy/psycopg traen en el texto la consulta, sus valores y el
# DETAIL de PostgreSQL (p. ej. "Key (rut)=(...) already exists"): datos de clientes.
# Desde [SQL: hasta la línea "(Background on this error ...)" de SQLAlchemy o el final.
_SQL_SENSIBLE = re.compile(r"\n?\[SQL: .*?(?=\n\(Background on this error|\Z)", re.DOTALL)
_PARAMETROS = re.compile(r"\n?\[parameters: .*$", re.MULTILINE)
_DETALLE_PG = re.compile(r"^DETAIL:.*\n?", re.MULTILINE)


def _limpiar(texto):
    if not isinstance(texto, str):
        return texto
    for patron in (_SQL_SENSIBLE, _PARAMETROS, _DETALLE_PG):
        texto = patron.sub("", texto)
    return texto


def _antes_de_enviar(evento, _hint):
    for excepcion in (evento.get("exception") or {}).get("values") or []:
        excepcion["value"] = _limpiar(excepcion.get("value"))
    for miga in (evento.get("breadcrumbs") or {}).get("values") or []:
        miga["message"] = _limpiar(miga.get("message"))
    entrada = evento.get("logentry")
    if entrada:
        entrada["message"] = _limpiar(entrada.get("message"))
        entrada["formatted"] = _limpiar(entrada.get("formatted"))
        if isinstance(entrada.get("params"), (list, tuple)):
            entrada["params"] = [_limpiar(str(p)) for p in entrada["params"]]
    return evento


def _antes_de_enviar_log(log, _hint):
    log["body"] = _limpiar(log.get("body"))
    return log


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
        # event_level: en el SDK 3.x logger.exception/error ya no crea issues si no se pide.
        integrations=[
            LoggingIntegration(
                level=logging.WARNING,
                event_level=logging.ERROR,
                breadcrumb_level=logging.WARNING,
            )
        ],
        data_collection={
            "user_info": False,
            "stack_frame_variables": False,
            "http_bodies": [],
            "database_query_data": False,
            "cookies": {"mode": "denylist", "terms": _SENSIBLES},
            "http_headers": {"request": {"mode": "denylist", "terms": _SENSIBLES}},
            "url_query_params": {"mode": "denylist", "terms": _SENSIBLES},
        },
        before_send=_antes_de_enviar,
        before_send_log=_antes_de_enviar_log,
        _experiments={"agent_setup_complete": True},
    )
