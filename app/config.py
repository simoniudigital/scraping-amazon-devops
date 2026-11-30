"""Configuración de la aplicación a partir de variables de entorno.

Todas tienen un valor por defecto para desarrollo local; en producción (Render) se
definen en render.yaml o las inyecta la propia plataforma.

| Variable            | Uso                                              | Por defecto          |
|---------------------|--------------------------------------------------|----------------------|
| APP_ENV             | development / production                         | development          |
| DATA_DIR            | Carpeta con los JSON de los scrapers             | <repo>/data          |
| LOG_LEVEL           | Nivel de los logs (DEBUG, INFO, WARNING...)      | INFO                 |
| RENDER_GIT_COMMIT   | Commit desplegado (lo define Render)             | GIT_COMMIT o "local" |
| RENDER_SERVICE_NAME | Nombre del servicio (lo define Render)           | local                |

La versión NO es una variable de entorno: se lee del archivo VERSION del repositorio, así viaja
dentro de la imagen con cada despliegue y no depende de la configuración del servicio en la nube.
"""
import os
from dataclasses import dataclass, field
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent


def leer_version():
    ruta = RAIZ / "VERSION"
    return ruta.read_text(encoding="utf-8").strip() if ruta.exists() else "dev"


@dataclass(frozen=True)
class Config:
    entorno: str = field(default_factory=lambda: os.environ.get("APP_ENV", "development"))
    data_dir: Path = field(default_factory=lambda: Path(os.environ.get("DATA_DIR", RAIZ / "data")))
    log_level: str = field(default_factory=lambda: os.environ.get("LOG_LEVEL", "INFO").upper())
    version: str = field(default_factory=leer_version)
    commit: str = field(default_factory=lambda: os.environ.get(
        "RENDER_GIT_COMMIT", os.environ.get("GIT_COMMIT", "local")))
    servicio: str = field(default_factory=lambda: os.environ.get("RENDER_SERVICE_NAME", "local"))

    @property
    def produccion(self):
        return self.entorno == "production"
