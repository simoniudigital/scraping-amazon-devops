"""Configuración de gunicorn (servidor WSGI de producción).

Render define PORT; WEB_CONCURRENCY permite escalar los workers sin cambiar código.
"""
import os

bind = f"0.0.0.0:{os.environ.get('PORT', '10000')}"
workers = int(os.environ.get("WEB_CONCURRENCY", "2"))
threads = int(os.environ.get("GUNICORN_THREADS", "2"))
timeout = 60
accesslog = "-"          # logs de acceso a la salida estándar (los muestra Render)
errorlog = "-"
loglevel = os.environ.get("LOG_LEVEL", "info").lower()
