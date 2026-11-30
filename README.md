# Scraping de un artículo de Amazon con flujo DevOps

[![CI](https://github.com/simoniudigital/scraping-amazon-devops/actions/workflows/ci.yml/badge.svg?branch=develop)](https://github.com/simoniudigital/scraping-amazon-devops/actions/workflows/ci.yml)
[![CD](https://github.com/simoniudigital/scraping-amazon-devops/actions/workflows/deploy.yml/badge.svg)](https://github.com/simoniudigital/scraping-amazon-devops/actions/workflows/deploy.yml)

| | Enlace |
|---|---|
| **Aplicación web (Render)** | https://scraping-amazon-devops.onrender.com |
| API | https://scraping-amazon-devops.onrender.com/api/ |
| Estado del servicio | https://scraping-amazon-devops.onrender.com/salud |
| Tablero estático (GitHub Pages) | https://simoniudigital.github.io/scraping-amazon-devops/ |
| Imagen Docker | `ghcr.io/simoniudigital/scraping-amazon-devops` |

> El plan gratuito de Render apaga el servicio tras 15 minutos sin tráfico: la primera visita puede tardar ~50 s.

## Contenido

1. [Introducción](#1-introducción)
2. [Arquitectura](#2-arquitectura)
3. [Estructura del proyecto](#3-estructura-del-proyecto)
4. [Instalación](#4-instalación)
5. [Uso](#5-uso)
6. [Automatización con GitHub Actions](#6-automatización-con-github-actions)
7. [Despliegue en Render](#7-despliegue-en-render)
8. [Flujo de trabajo con Git](#8-flujo-de-trabajo-con-git)
9. [Ética y limitaciones](#9-ética-y-limitaciones)

## 1. Introducción

Proyecto del curso **Programación para Análisis de Datos** (IU Digital, grupo PREICA2602B020048).
Integrantes: Simón Castaño Ríos, Juan Pablo Gonzalez Gil y Luisa Fernanda Gómez Quiroz.
Docente: Andrés Felipe Palacio.

Se analiza el artículo *HSHFKLH – 3 piezas de arte de pared de lienzo de mujeres afroamericanas*
de Amazon (ASIN [`B0D21SJ6BR`](https://www.amazon.com/dp/B0D21SJ6BR)). El proyecto creció en tres etapas:

| Evidencia | Qué se construyó |
|---|---|
| **EA1** | Extracción de la ficha con BeautifulSoup, Selenium y Scrapy, y comparación de los tres métodos. |
| **EA2** | Control de versiones con Git/GitHub, pruebas automatizadas, CI y despliegue de un tablero estático en GitHub Pages. |
| **EA3** | Aplicación web (Flask) con API REST, empaquetada en Docker, con CI/CD que la despliega en la nube (Render) y verifica producción. |

## 2. Arquitectura

```mermaid
flowchart LR
    A[Amazon] -- scrapers --> D[(data/*.json)]
    D --> W[App Flask + gunicorn]
    W -- Docker --> R[Render<br/>scraping-amazon-devops.onrender.com]
    D --> S[generar_sitio.py] --> P[GitHub Pages]
    G[GitHub Actions] -. prueba, construye y despliega .-> R
    G -.-> P
    G -.-> I[(ghcr.io)]
```

- Los **scrapers** guardan los resultados en `data/`.
- La **aplicación web** (`app/`) lee esos JSON y los sirve como página interactiva y como API.
- **GitHub Actions** valida cada cambio, construye la imagen Docker y despliega en Render y GitHub Pages.

## 3. Estructura del proyecto

```
app/                        Aplicación web Flask
  __init__.py               create_app(): rutas, cabeceras de seguridad, logs y manejo de errores
  config.py                 Configuración por variables de entorno
  datos.py                  Lectura de los resultados de los scrapers
  templates/ static/        Página HTML, estilos y JavaScript (filtro de reseñas)
scraping/                   Scrapers de la EA1 y generador del tablero estático
tests/                      36 pruebas con pytest (scrapers, tablero y app web)
data/                       Resultados de la extracción (JSON, CSV, captura)
notebooks/                  Cuadernos Jupyter de cada evidencia
docs/                       Informes entregados
Dockerfile  .dockerignore   Imagen de producción
gunicorn.conf.py  wsgi.py   Servidor WSGI y punto de entrada
render.yaml                 Infraestructura como código (Blueprint de Render)
.github/workflows/          ci.yml · deploy.yml · actualizar-datos.yml
```

## 4. Instalación

Requisitos: Python 3.11 o 3.12 (y Google Chrome para el scraper de Selenium).

```bash
git clone https://github.com/simoniudigital/scraping-amazon-devops.git
cd scraping-amazon-devops
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
python -m pip install -r requirements-dev.txt           # scrapers + app + pytest + ruff
```

| Archivo | Para qué |
|---|---|
| `requirements.txt` | Scrapers (requests, BeautifulSoup, Selenium, Scrapy, pandas) |
| `requirements-app.txt` | Solo la app web (Flask, gunicorn); es lo que lleva la imagen Docker |
| `requirements-dev.txt` | Todo lo anterior más pytest y ruff |

## 5. Uso

### Aplicación web en local

```bash
python wsgi.py                          # http://127.0.0.1:5000 (modo desarrollo)
gunicorn wsgi:app                       # como en producción (Linux/macOS)
```

Con Docker:

```bash
docker build -t scraping-app .
docker run -p 8000:10000 scraping-app   # http://localhost:8000
```

### API

| Método y ruta | Respuesta |
|---|---|
| `GET /salud` | Estado, entorno, versión y **commit desplegado**. Lo usan Render y el pipeline de CD. |
| `GET /api/` | Lista de endpoints. |
| `GET /api/producto` | Ficha: título, precio, moneda, calificación, histograma de estrellas, características. |
| `GET /api/metodos` | Comparación de BeautifulSoup, Selenium y Scrapy (tiempo, campos, reseñas). |
| `GET /api/resenas?min_estrellas=N` | Reseñas destacadas con al menos N estrellas (1-5). Valor inválido → `400`. |

```bash
curl https://scraping-amazon-devops.onrender.com/api/resenas?min_estrellas=5
```

### Variables de entorno de la app

| Variable | Uso | Por defecto |
|---|---|---|
| `APP_ENV` | `development` / `production` | `development` |
| `LOG_LEVEL` | Nivel de logs | `INFO` |
| `DATA_DIR` | Carpeta con los JSON de los scrapers | `data/` |
| `PORT` | Puerto de gunicorn (lo define Render) | `10000` |
| `WEB_CONCURRENCY` / `GUNICORN_THREADS` | Procesos e hilos de gunicorn (escalado vertical) | `2` / `2` |
| `RENDER_GIT_COMMIT` | Commit desplegado (lo define Render; en CI se usa `GIT_COMMIT`) | `local` |

La **versión** no es una variable de entorno: está en el archivo [`VERSION`](VERSION), viaja dentro de la imagen
y se muestra en `/salud` y en la cabecera `X-App-Version`. El CD comprueba que producción reporte esa versión.

### Scrapers y pruebas

```bash
python scraping/scraper_beautifulsoup.py   # requests + BeautifulSoup
python scraping/scraper_selenium.py        # Chrome (agrega --headless para no abrir ventana)
python scraping/scraper_scrapy.py          # Spider de Scrapy
python scraping/comparar_resultados.py     # tablas CSV/Excel
pytest                                     # pruebas (no necesitan internet)
ruff check .                               # estilo de código
```

## 6. Automatización con GitHub Actions

| Workflow | Disparador | Jobs |
|---|---|---|
| [`ci.yml`](.github/workflows/ci.yml) | push a `develop`, `feature/**`, `fix/**`, `chore/**`; pull request a `develop`/`main` | `lint` → `pruebas` (3.11, 3.12) · `contenedor` |
| [`deploy.yml`](.github/workflows/deploy.yml) | push a `main`; manual | `ci` → `construir-sitio` → `desplegar-pages` · `imagen` · `desplegar-render` |
| [`actualizar-datos.yml`](.github/workflows/actualizar-datos.yml) | lunes 8:00 a. m. (Colombia); manual | `scraping` → pull request con datos nuevos |

### CI (`ci.yml`) paso a paso

1. **`lint`** — `ruff check . --output-format=github`: errores de estilo como anotaciones en el pull request.
2. **`pruebas`** (matriz Python 3.11 y 3.12, en paralelo) — instala `requirements-dev.txt` con caché de pip,
   ejecuta `pytest --junitxml=…` (incluye Selenium con el Chrome del runner) y sube el reporte como artefacto.
3. **`contenedor`** — `docker build`, ejecuta la imagen como en producción, espera a `/salud`, prueba
   `/api/producto`, `/api/metodos`, `/api/resenas`, `/` y un `404`, y verifica que el proceso no corre como root.

### CD (`deploy.yml`) paso a paso

1. **`ci`** — reutiliza `ci.yml` (`workflow_call`): nada se publica si CI falla.
2. **`construir-sitio` → `desplegar-pages`** — genera el tablero estático y lo publica en GitHub Pages (OIDC, sin tokens guardados).
3. **`imagen`** — construye la imagen y la sube a `ghcr.io` con las etiquetas `<commit>` y `latest` usando el `GITHUB_TOKEN`.
4. **`desplegar-render`** (entorno `produccion`):
   1. `POST` al **deploy hook** de Render (secreto `RENDER_DEPLOY_HOOK_URL`).
   2. Consulta `/salud` cada 20 s (máx. 15 min) hasta que el servicio reporte **el mismo commit** que se fusionó.
   3. Pruebas de humo contra producción.

`concurrency: despliegue-produccion` evita dos despliegues simultáneos.

### Secretos y variables del repositorio

| Nombre | Tipo | Valor / origen |
|---|---|---|
| `RENDER_DEPLOY_HOOK_URL` | Secreto | Render → servicio → *Settings* → *Deploy Hook*. Nunca se imprime en los logs. |
| `RENDER_URL` | Variable | `https://scraping-amazon-devops.onrender.com`. Si no existe, el job de Render se omite. |
| `GITHUB_TOKEN` | Automático | Lo crea GitHub en cada ejecución; se usa para GHCR y los pull requests de datos. |

Configuración con GitHub CLI:

```bash
gh variable set RENDER_URL --body "https://scraping-amazon-devops.onrender.com"
gh secret set RENDER_DEPLOY_HOOK_URL        # pega la URL del deploy hook cuando lo pida
```

## 7. Despliegue en Render

El servicio se define como código en [`render.yaml`](render.yaml) (Blueprint):

| Ajuste | Valor | Motivo |
|---|---|---|
| `runtime` | `docker` | Render construye el mismo `Dockerfile` que valida el CI. |
| `plan` / `region` | `free` / `virginia` | Gratuito, sin tarjeta; región más cercana a Colombia. |
| `branch` | `main` | Solo se despliega la rama estable. |
| `healthCheckPath` | `/salud` | Render no envía tráfico a una versión que no responde. |
| `autoDeployTrigger` | `off` | El despliegue lo dispara GitHub Actions **después** de que pasan las pruebas. |
| `envVars` | `APP_ENV`, `LOG_LEVEL`, `WEB_CONCURRENCY`, `GUNICORN_THREADS` | Configuración de producción versionada en Git. |

Pasos para reproducir el despliegue:

1. En Render: **New → Blueprint**, conectar `simoniudigital/scraping-amazon-devops`, rama `main`, y **Deploy Blueprint**.
   Render crea el servicio `scraping-amazon-devops` y hace el primer despliegue.
2. Copiar el **Deploy Hook** del servicio y guardarlo como secreto `RENDER_DEPLOY_HOOK_URL` en GitHub.
3. Crear la variable `RENDER_URL` con la URL pública del servicio.
4. Desde ahí, cada pull request fusionado en `main` se prueba, se despliega y se verifica solo.
   Para volver a desplegar a mano: pestaña **Actions → CD → Run workflow**.

Escalabilidad: más procesos con `WEB_CONCURRENCY`, más instancias desde el plan de Render, y la misma imagen
de `ghcr.io` se puede ejecutar en cualquier otro proveedor de contenedores.

## 8. Flujo de trabajo con Git

| Rama | Uso |
|---|---|
| `main` | Versión estable; solo recibe pull requests de `develop`; cada push despliega. |
| `develop` | Integración de funcionalidades. |
| `feature/*`, `fix/*`, `chore/*` | Una rama por cambio; entran a `develop` por pull request con CI en verde. |
| `datos/actualizacion-automatica` | La crea el workflow programado de extracción. |

Commits en imperativo con cuerpo explicativo; fusión con *merge commit* para conservar el historial de cada pull request.
Versiones: 1.0 (EA2), 1.1, 1.1.1 y 1.2.x (EA3); la versión actual está en `VERSION`.

## 9. Ética y limitaciones

- `/dp/` está permitido en el `robots.txt` de Amazon y Scrapy se ejecuta con `ROBOTSTXT_OBEY = True`;
  una petición por método, con retardo; solo datos públicos, sin nombres de usuarios; uso académico.
- Amazon a veces responde con captcha o pide iniciar sesión para ver reseñas. El código lo detecta, **no lo evade**
  y conserva los datos anteriores (desde GitHub Actions, en EE. UU., es habitual).
- Amazon muestra el precio según el país de la visita (COP desde Colombia, USD desde EE. UU.); cada registro
  guarda `precio` y `moneda`.
- Los pull requests que abre el workflow programado con el `GITHUB_TOKEN` no ejecutan CI automáticamente;
  para validarlos se cierra y se vuelve a abrir el pull request.
