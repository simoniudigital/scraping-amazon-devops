# Imagen de producción de la aplicación web (la construye Render y la valida el CI).
FROM python:3.12-slim

# Sin archivos .pyc, logs sin búfer (se ven en tiempo real en Render) y pip sin caché
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    APP_ENV=production \
    PORT=10000

WORKDIR /srv

# Usuario sin privilegios: el proceso no corre como root
RUN useradd --create-home --uid 10001 app

# Primero las dependencias: esta capa se reutiliza mientras requirements-app.txt no cambie
COPY requirements-app.txt .
RUN pip install -r requirements-app.txt

COPY VERSION gunicorn.conf.py wsgi.py ./
COPY app/ app/
COPY data/*.json data/

USER app
EXPOSE 10000

# Docker (y el CI) marcan el contenedor como sano solo si /salud responde 200
HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
  CMD python -c "import os, urllib.request; urllib.request.urlopen(f'http://127.0.0.1:{os.environ[\"PORT\"]}/salud', timeout=4)"

CMD ["gunicorn", "wsgi:app"]
